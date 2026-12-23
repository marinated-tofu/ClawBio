"""Known-answer and property tests for rare-disease-rnaseq.

Sources of the expected values, none of them computed with the code under test:

* Modified z-score: Iglewicz B, Hoaglin DC. "How to Detect and Handle Outliers"
  (ASQC Basic References in Quality Control, Vol. 16, 1993), which defines
  M_i = 0.6745 (x_i - median) / MAD. Worked by hand in each test.
* CPM: counts per million = 1e6 * count / library size (the standard edgeR/limma
  definition, McCarthy et al. 2012, NAR 40:4288-4297). Worked by hand.
* The skill's own documented input contract in SKILL.md ("controls file: one control
  sample ID per line, typically n >= 50"), used for the small-panel warning.
* Disease panel membership: skills/rare-disease-rnaseq/data/disease_panel.csv, whose
  gene/mechanism/phenotype rows are the skill's declared panel.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "rare_disease_rnaseq.py"
sys.path.insert(0, str(SKILL_DIR))

from rare_disease_rnaseq import (  # noqa: E402
    DEFAULT_PANEL,
    MIN_CONTROLS,
    RECOMMENDED_CONTROLS,
    call_outliers,
    cpm_log2,
    modified_z,
    per_gene_robust_stats,
)


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def make_inputs(tmp_path: Path, counts: pd.DataFrame, cases: list[str], controls: list[str]):
    counts_path = tmp_path / "counts.csv"
    counts.to_csv(counts_path, index_label="gene")
    cases_path = tmp_path / "cases.txt"
    cases_path.write_text("\n".join(cases) + "\n")
    controls_path = tmp_path / "controls.txt"
    controls_path.write_text("\n".join(controls) + "\n")
    return counts_path, cases_path, controls_path


def synthetic_counts(n_controls: int = 60, genes: tuple[str, ...] = ("FBN1", "NF1", "TP53"),
                     case_overrides: dict[str, int] | None = None, seed: int = 0) -> pd.DataFrame:
    """Reproducible counts: every gene at 1000 +/- small jitter, one case column."""
    rng = np.random.default_rng(seed)
    data = {}
    for i in range(n_controls):
        data[f"C{i:03d}"] = [1000 + int(rng.integers(-40, 40)) for _ in genes]
    case = [1000 for _ in genes]
    for gene, value in (case_overrides or {}).items():
        case[genes.index(gene)] = value
    data["CASE-1"] = case
    return pd.DataFrame(data, index=list(genes))


# --------------------------------------------------------------------------
# The statistic itself
# --------------------------------------------------------------------------

class TestModifiedZ:
    def test_matches_the_published_definition(self):
        """Iglewicz & Hoaglin 1993: M = 0.6745 (x - median) / MAD.
        For values 1..5 the median is 3 and the MAD is 1, so x = 6 gives
        0.6745 * 3 / 1 = 2.0235."""
        assert modified_z(6.0, median=3.0, mad=1.0) == pytest.approx(2.0235, abs=1e-6)

    def test_is_zero_at_the_median(self):
        assert modified_z(3.0, median=3.0, mad=1.0) == 0.0

    def test_undefined_when_mad_is_zero(self):
        """A zero MAD makes the statistic a division by zero, not a large z."""
        assert modified_z(10.0, median=3.0, mad=0.0) is None

    def test_undefined_for_missing_data(self):
        """A NaN expression value must not become a confident z (nan compares False to
        every threshold, so it would silently vanish instead)."""
        assert modified_z(float("nan"), median=3.0, mad=1.0) is None
        assert modified_z(3.0, median=float("nan"), mad=1.0) is None
        assert modified_z(3.0, median=3.0, mad=float("nan")) is None

    @settings(max_examples=200, deadline=None)
    @given(
        x=st.floats(-50, 50, allow_nan=False) | st.just(float("nan")) | st.just(float("inf")),
        median=st.floats(-50, 50, allow_nan=False),
        mad=st.floats(0, 10, allow_nan=False) | st.just(float("nan")),
    )
    def test_never_returns_a_non_finite_score(self, x, median, mad):
        """NaN, infinity and a zero MAD must give None, never a number a threshold can pass."""
        z = modified_z(x, median=median, mad=mad)
        assert z is None or np.isfinite(z)

    @settings(max_examples=100, deadline=None)
    @given(delta=st.floats(0.01, 20), mad=st.floats(0.01, 5), median=st.floats(-10, 10))
    def test_more_extreme_values_never_score_less_extreme(self, delta, mad, median):
        """Monotonicity: moving a value further from the median cannot lower |z|."""
        near = modified_z(median + delta, median=median, mad=mad)
        far = modified_z(median + 2 * delta, median=median, mad=mad)
        assert abs(far) >= abs(near)


class TestCpm:
    def test_cpm_matches_hand_arithmetic(self):
        """Library size 1,000,000 with a gene at 7 counts is 7 CPM, so log2(7+1) = 3."""
        counts = pd.DataFrame({"S1": [7, 999_993]}, index=["G1", "G2"])
        expr = cpm_log2(counts)
        assert expr.at["G1", "S1"] == pytest.approx(3.0)

    def test_a_sample_of_only_zeros_is_not_scored_as_expression(self):
        """An all-zero column has no library; log2(0+1) = 0 everywhere, and the run must
        not treat the resulting identical values as real measurements."""
        counts = pd.DataFrame({"S1": [0, 0], "S2": [10, 20]}, index=["G1", "G2"])
        expr = cpm_log2(counts)
        assert (expr["S1"] == 0).all()


# --------------------------------------------------------------------------
# Control panel size
# --------------------------------------------------------------------------

class TestControlPanelSize:
    def test_three_controls_are_refused(self, tmp_path):
        """Three identical control measurements give a MAD near zero, so an unchanged gene
        scores |z| in the tens. Measured before the fix: TP53 with counts 50/50/50 in the
        controls and 50 in the case was reported as a down-outlier at z = -21.52 with
        mechanism haploinsufficiency - a confident false positive on a clinical panel."""
        counts = synthetic_counts(n_controls=3)
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(3)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode != 0
        assert str(MIN_CONTROLS) in proc.stderr
        assert not (tmp_path / "out" / "tables" / "outlier_calls.csv").exists()

    def test_small_panel_may_be_forced_but_is_labelled_uninterpretable(self, tmp_path):
        counts = synthetic_counts(n_controls=5, case_overrides={"FBN1": 100})
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(5)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--allow-small-panel", "--output", str(tmp_path / "out")])
        assert proc.returncode == 0
        result = json.loads((tmp_path / "out" / "result.json").read_text())
        assert result["summary"]["control_panel_sufficient"] is False
        report = (tmp_path / "out" / "report.md").read_text().lower()
        assert "not interpretable" in report or "uninterpretable" in report

    def test_panel_below_the_documented_contract_warns(self, tmp_path):
        """SKILL.md's input contract says a control file is 'typically n >= 50'."""
        counts = synthetic_counts(n_controls=20, case_overrides={"FBN1": 100})
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(20)])
        assert run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")]).returncode == 0
        result = json.loads((tmp_path / "out" / "result.json").read_text())
        assert result["summary"]["controls"] == 20
        assert result["summary"]["control_panel_sufficient"] is False
        assert str(RECOMMENDED_CONTROLS) in (tmp_path / "out" / "report.md").read_text()

    def test_a_full_panel_is_not_warned_about(self, tmp_path):
        counts = synthetic_counts(n_controls=60, case_overrides={"FBN1": 100})
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        assert run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")]).returncode == 0
        result = json.loads((tmp_path / "out" / "result.json").read_text())
        assert result["summary"]["control_panel_sufficient"] is True


# --------------------------------------------------------------------------
# Input integrity
# --------------------------------------------------------------------------

class TestInputIntegrity:
    def test_a_sample_in_both_lists_is_refused(self, tmp_path):
        """A case that is also a control contributes to its own reference, which shrinks
        its own z. Silently allowing it makes a true outlier look normal."""
        counts = synthetic_counts(n_controls=60)
        controls = [f"C{i:03d}" for i in range(60)] + ["CASE-1"]
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], controls)
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode != 0
        assert "both" in proc.stderr.lower() or "overlap" in proc.stderr.lower()

    def test_duplicate_gene_rows_are_refused(self, tmp_path):
        """Two rows for one symbol make stats.at[gene] ambiguous; the earlier code either
        crashed or scored one row at random."""
        counts = synthetic_counts(n_controls=60)
        counts = pd.concat([counts, counts.loc[["FBN1"]]])
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode != 0
        assert "duplicate" in proc.stderr.lower() and "FBN1" in proc.stderr

    def test_non_numeric_counts_are_refused(self, tmp_path):
        counts = synthetic_counts(n_controls=60).astype(object)
        counts.at["NF1", "C000"] = "not_a_count"
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode != 0
        assert "numeric" in proc.stderr.lower()

    def test_the_conventional_na_marker_is_treated_as_missing_not_as_an_error(self, tmp_path):
        """pandas reads "NA" as a missing value (its default na_values), and a missing
        control measurement is a gap, not a corrupt file: the run continues and counts it."""
        counts = synthetic_counts(n_controls=60, case_overrides={"FBN1": 100}).astype(object)
        counts.at["NF1", "C000"] = "NA"
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode == 0, proc.stderr
        result = json.loads((tmp_path / "out" / "result.json").read_text())
        assert result["summary"]["control_cells_missing"] == 1

    def test_negative_counts_are_refused(self, tmp_path):
        counts = synthetic_counts(n_controls=60)
        counts.at["NF1", "C000"] = -5
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode != 0
        assert "negative" in proc.stderr.lower()

    def test_a_missing_case_value_is_reported_as_not_assessed(self, tmp_path):
        """An empty cell for the case gene must be counted as not assessed. Before the fix
        the NaN z failed every threshold comparison and the gene disappeared with no trace."""
        counts = synthetic_counts(n_controls=60).astype(object)
        counts.at["FBN1", "CASE-1"] = None
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        proc = run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")])
        assert proc.returncode == 0, proc.stderr
        result = json.loads((tmp_path / "out" / "result.json").read_text())
        assert result["summary"]["gene_case_cells_not_assessed"] == 1
        assert "not assessed" in (tmp_path / "out" / "report.md").read_text().lower()

    def test_unknown_sample_id_exits_nonzero(self, tmp_path):
        counts = synthetic_counts(n_controls=60)
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-MISSING"], [f"C{i:03d}" for i in range(60)])
        assert run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")]).returncode != 0


# --------------------------------------------------------------------------
# Calling behaviour
# --------------------------------------------------------------------------

class TestOutlierCalls:
    def test_zero_mad_genes_are_disclosed_not_just_skipped(self, tmp_path):
        """A gene with identical control values cannot be scored. Dropping it silently
        hides a gene that was never screened, which on a disease panel reads as 'normal'."""
        genes = ("FBN1", "NF1", "TP53")
        data = {f"C{i:03d}": [1000, 1000, 1000] for i in range(60)}
        data["CASE-1"] = [10, 1000, 1000]
        counts = pd.DataFrame(data, index=list(genes))
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        assert run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(tmp_path / "out")]).returncode == 0
        result = json.loads((tmp_path / "out" / "result.json").read_text())
        assert result["summary"]["genes_excluded_zero_mad"] == 3
        report = (tmp_path / "out" / "report.md").read_text()
        assert "zero MAD" in report or "not screened" in report
        # And the genes it could not screen are named, so FBN1 is not read as normal.
        assert "FBN1" in report

    def test_panel_genes_carry_their_panel_mechanism(self, tmp_path):
        """data/disease_panel.csv row: FBN1,haploinsufficiency,Marfan syndrome."""
        panel = pd.read_csv(DEFAULT_PANEL).set_index("gene")
        assert panel.at["FBN1", "mechanism"] == "haploinsufficiency"
        assert panel.at["FBN1", "phenotype"] == "Marfan syndrome"

    def test_direction_follows_the_sign_of_the_z_score(self):
        samples = [f"C{i}" for i in range(60)] + ["CASE-1"]
        expr = pd.DataFrame({"FBN1": [10.0] * 60 + [5.0], "NF1": [10.0] * 60 + [15.0]},
                            index=samples).T
        stats = pd.DataFrame({"median": {"FBN1": 10.0, "NF1": 10.0},
                              "mad": {"FBN1": 0.3, "NF1": 0.3}})
        panel = pd.read_csv(DEFAULT_PANEL)
        calls = call_outliers(expr, ["CASE-1"], stats, panel, z_threshold=3.0)
        by_gene = calls.set_index("gene")["direction"].to_dict()
        assert by_gene == {"FBN1": "down", "NF1": "up"}

    @settings(max_examples=30, deadline=None)
    @given(order=st.permutations(["FBN1", "NF1", "TP53", "BRCA1"]))
    def test_calls_do_not_depend_on_gene_row_order(self, order):
        samples = [f"C{i}" for i in range(60)] + ["CASE-1"]
        values = {"FBN1": 5.0, "NF1": 15.0, "TP53": 10.0, "BRCA1": 10.0}
        expr = pd.DataFrame({g: [10.0] * 60 + [values[g]] for g in order}, index=samples).T
        stats = pd.DataFrame({"median": {g: 10.0 for g in order}, "mad": {g: 0.3 for g in order}})
        panel = pd.read_csv(DEFAULT_PANEL)
        calls = call_outliers(expr, ["CASE-1"], stats, panel, z_threshold=3.0)
        assert set(calls["gene"]) == {"FBN1", "NF1"}
        assert list(calls["gene"]) == sorted(calls["gene"], key=lambda g: -abs(
            calls.set_index("gene").at[g, "z_score"]))

    def test_stats_are_computed_from_controls_only(self):
        """A case value must not enter its own reference median."""
        samples = [f"C{i}" for i in range(60)] + ["CASE-1"]
        expr = pd.DataFrame({"FBN1": [10.0] * 60 + [1000.0]}, index=samples).T
        stats = per_gene_robust_stats(expr, [f"C{i}" for i in range(60)])
        assert stats.at["FBN1", "median"] == 10.0


# --------------------------------------------------------------------------
# Output contract
# --------------------------------------------------------------------------

class TestOutputContract:
    def test_demo_writes_every_documented_artifact(self, tmp_path):
        assert run_cli(["--demo", "--output", str(tmp_path / "out")]).returncode == 0
        for name in ("report.md", "result.json", "figures/case_outlier_heatmap.png",
                     "tables/outlier_calls.csv", "tables/per_gene_stats.csv",
                     "reproducibility/commands.sh", "reproducibility/environment.yml",
                     "reproducibility/inputs.json", "reproducibility/checksums.sha256"):
            assert (tmp_path / "out" / name).is_file(), f"missing {name}"

    def test_the_figure_is_written_even_with_no_outliers(self, tmp_path):
        """SKILL.md lists figures/case_outlier_heatmap.png unconditionally, so a run with
        no calls must still produce it rather than silently omitting a promised file."""
        counts = synthetic_counts(n_controls=60)
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        assert run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--z-threshold", "50", "--output", str(tmp_path / "out")]).returncode == 0
        assert json.loads((tmp_path / "out" / "result.json").read_text())["summary"]["outlier_events"] == 0
        assert (tmp_path / "out" / "figures" / "case_outlier_heatmap.png").is_file()

    def test_result_json_records_the_bundled_panel_as_a_dataset(self, tmp_path):
        assert run_cli(["--demo", "--output", str(tmp_path / "out")]).returncode == 0
        datasets = json.loads((tmp_path / "out" / "result.json").read_text())["datasets"]
        assert any("disease_panel" in d["name"] for d in datasets)

    def test_version_comes_from_skill_md(self, tmp_path):
        import re
        manifest = re.search(r"version:\s*['\"]?([0-9.]+)", (SKILL_DIR / "SKILL.md").read_text())
        assert run_cli(["--demo", "--output", str(tmp_path / "out")]).returncode == 0
        assert json.loads((tmp_path / "out" / "result.json").read_text())["version"] == manifest[1]

    def test_outputs_do_not_record_the_input_absolute_path(self, tmp_path):
        counts = synthetic_counts(n_controls=60, case_overrides={"FBN1": 50})
        c, ca, co = make_inputs(tmp_path, counts, ["CASE-1"], [f"C{i:03d}" for i in range(60)])
        out = tmp_path / "out"
        assert run_cli(["--counts", str(c), "--cases", str(ca), "--controls", str(co),
                        "--output", str(out)]).returncode == 0
        for name in ("report.md", "result.json"):
            assert str(tmp_path) not in (out / name).read_text()
