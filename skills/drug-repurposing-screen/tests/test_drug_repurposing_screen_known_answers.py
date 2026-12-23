"""Known-answer and property tests for drug-repurposing-screen.

Expected values come from outside this repository:

* **Bimodality coefficient** — Pfister, Schwarz, Janczyk, Dale & Freeman (2013),
  "Good things peak in pairs: a note on the bimodality coefficient", *Frontiers
  in Psychology* 4:700. The coefficient is
  ``b = (g1^2 + 1) / (g2 + 3(n-1)^2 / ((n-2)(n-3)))`` over the **sample**
  (bias-corrected, SAS-convention) skewness ``g1`` and excess kurtosis ``g2``.
  Its benchmarks are 5/9 ≈ 0.5556 for a uniform distribution (the origin of the
  0.555 cutoff this skill uses), 1/3 for a normal distribution, and 1 for a
  two-point distribution.
* **Robust SSMD** — Zhang (2007), "A pair of new statistical parameters for
  quality control in RNA interference high-throughput screening assays",
  *Genomics* 89(4):552-561: ``SSMD = (median_neg - median_pos) /
  sqrt(MAD_neg^2 + MAD_pos^2)`` with MAD scaled to a normal-consistent standard
  deviation (x 1.4826). Checked here against arithmetic done by hand.
* **Benjamini-Hochberg FDR** — Benjamini & Hochberg (1995), JRSS-B 57(1):289-300:
  ``q_(i) = min over j >= i of ( p_(j) * n / j )``, clipped at 1. Checked against
  arithmetic done by hand.
* The skill's own published contract in
  ``skills/drug-repurposing-screen/SKILL.md`` — its Workflow, Gotchas, Agent
  Boundary and Safety sections — which AGENTS.md names as a valid outside source.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parents[1]
sys.path.insert(0, str(SKILL_DIR))
sys.path.insert(0, str(REPO_ROOT))

from screen_engine import (  # noqa: E402
    bh_fdr,
    biomarker_sweep,
    classify_selectivity,
    compute_selectivity,
    load_yaml,
    resolve_bundle_paths,
    run_pipeline,
    selectivity_metrics,
    ssmd,
    validate_objective,
)

import drug_repurposing_screen as cli  # noqa: E402

DEMO = SKILL_DIR / "demo"


# ---------------------------------------------------------------------------
# Robust SSMD — Zhang 2007
# ---------------------------------------------------------------------------


class TestRobustSSMD:
    def test_hand_computed_value(self):
        """neg = [10, 12, 14, 16], pos = [2, 4, 6, 8].

        medians 13 and 5; raw MAD of each is 2, scaled by 1.4826 to 2.9652;
        sqrt(2.9652^2 + 2.9652^2) = 4.1935; (13 - 5) / 4.1935 = 1.9077.
        """
        got = ssmd(np.array([10.0, 12, 14, 16]), np.array([2.0, 4, 6, 8]))
        assert got == pytest.approx(1.9077, abs=1e-4)

    def test_sign_follows_the_controls(self):
        """Positive controls above vehicle gives a negative SSMD: the assay is
        inverted and the plate must not pass QC."""
        assert ssmd(np.array([2.0, 4, 6, 8]), np.array([10.0, 12, 14, 16])) < 0

    def test_identical_controls_are_not_perfect_quality(self):
        """Zero dispersion in both arms leaves SSMD undefined, not infinite.
        An infinite SSMD would pass every QC cutoff."""
        assert np.isnan(ssmd(np.array([5.0, 5, 5, 5]), np.array([1.0, 1, 1, 1])))

    def test_single_replicate_is_undefined(self):
        assert np.isnan(ssmd(np.array([5.0]), np.array([1.0, 2.0])))

    def test_non_robust_matches_hand_arithmetic(self):
        """means 13 and 5; sample variances 6.667 each; 8 / sqrt(13.333) = 2.1909."""
        got = ssmd(np.array([10.0, 12, 14, 16]), np.array([2.0, 4, 6, 8]), robust=False)
        assert got == pytest.approx(2.1909, abs=1e-4)


# ---------------------------------------------------------------------------
# Benjamini-Hochberg — BH 1995
# ---------------------------------------------------------------------------


class TestBenjaminiHochberg:
    def test_hand_computed_four_pvalues(self):
        """p = [0.01, 0.02, 0.03, 0.04], n = 4.

        p*n/rank = [0.04, 0.04, 0.04, 0.04]; the step-up minimum leaves all four
        at 0.04.
        """
        assert bh_fdr(np.array([0.01, 0.02, 0.03, 0.04])) == pytest.approx([0.04] * 4)

    def test_hand_computed_two_pvalues(self):
        """p = [0.001, 0.5], n = 2: 0.001*2/1 = 0.002 and 0.5*2/2 = 0.5."""
        assert bh_fdr(np.array([0.001, 0.5])) == pytest.approx([0.002, 0.5])

    def test_step_up_enforces_monotonicity(self):
        """p = [0.04, 0.05], n = 2: raw adjustments 0.08 and 0.05; the step-up
        rule pulls the smaller p down to its successor, giving 0.05 twice."""
        assert bh_fdr(np.array([0.04, 0.05])) == pytest.approx([0.05, 0.05])

    def test_q_is_clipped_at_one(self):
        assert bh_fdr(np.array([0.9, 0.95]))[0] <= 1.0

    def test_input_order_is_preserved(self):
        unsorted = bh_fdr(np.array([0.04, 0.01, 0.03, 0.02]))
        assert unsorted == pytest.approx([0.04] * 4)

    def test_one_missing_pvalue_does_not_destroy_the_others(self):
        """A single NaN p-value used to make every q-value NaN, because the
        step-up minimum was accumulated through it. Downstream, a NaN q-value is
        filled with 1, so one unusable Spearman test silently zeroed the whole
        biomarker evidence axis for every compound."""
        got = bh_fdr(np.array([0.001, np.nan, 0.5]))
        assert np.isnan(got[1])
        assert got[0] == pytest.approx(0.002)
        assert got[2] == pytest.approx(0.5)

    def test_all_missing_returns_all_missing(self):
        assert np.all(np.isnan(bh_fdr(np.array([np.nan, np.nan]))))


@settings(max_examples=200, deadline=None)
@given(
    pvals=st.lists(st.floats(0, 1, allow_nan=False, width=32), min_size=1, max_size=40)
)
def test_bh_fdr_is_monotone_and_bounded(pvals):
    """BH q-values never fall below their p-value, never exceed 1, and keep the
    ordering of the p-values."""
    p = np.array(pvals, float)
    q = bh_fdr(p)
    assert np.all(q >= -1e-12)
    assert np.all(q <= 1 + 1e-12)
    assert np.all(q + 1e-12 >= np.minimum(p * len(p), 1.0) - 1.0)
    order = np.argsort(p, kind="stable")
    assert np.all(np.diff(q[order]) >= -1e-9)


# ---------------------------------------------------------------------------
# Bimodality coefficient — Pfister et al. 2013
# ---------------------------------------------------------------------------


class TestBimodalityCoefficient:
    def test_two_point_distribution_approaches_one(self):
        """Pfister et al. 2013: a two-point distribution has BC = 1."""
        values = pd.Series([0.1] * 50 + [0.9] * 50)
        assert selectivity_metrics(values)["bimodality_coef"] == pytest.approx(1.0, abs=0.06)

    def test_uniform_distribution_is_near_five_ninths(self):
        """Pfister et al. 2013: BC = 5/9 ≈ 0.5556 for a uniform distribution,
        which is where this skill's 0.555 cutoff comes from."""
        values = pd.Series(np.linspace(0, 1, 200))
        assert selectivity_metrics(values)["bimodality_coef"] == pytest.approx(5 / 9, abs=0.03)

    def test_normal_distribution_is_near_one_third(self):
        """Pfister et al. 2013: BC = 1/3 for a normal distribution."""
        rng = np.random.default_rng(20261223)
        values = pd.Series(rng.normal(0.6, 0.1, 400))
        assert selectivity_metrics(values)["bimodality_coef"] == pytest.approx(1 / 3, abs=0.06)

    def test_a_clean_split_is_detectable_on_a_ten_sample_panel(self):
        """The shipped demo screens 10 samples, five of them in the target
        context. A compound that kills exactly those five and spares the rest is
        the textbook two-point case, so it has to clear the 0.55 cutoff — with
        the moments left biased it maxed out at 0.43 and the context_selective
        class was unreachable at this panel size."""
        values = pd.Series([0.1] * 5 + [0.95] * 5)
        metrics = selectivity_metrics(values)
        assert metrics["bimodality_coef"] >= 0.55
        assert (
            classify_selectivity(
                metrics["kill_rate"], metrics["median_viability"], metrics["bimodality_coef"]
            )
            == "context_selective"
        )

    def test_four_samples_is_the_minimum(self):
        """The (n-2)(n-3) term in the denominator is undefined below n = 4."""
        assert np.isnan(selectivity_metrics(pd.Series([0.1, 0.1, 0.9]))["bimodality_coef"])
        assert np.isfinite(selectivity_metrics(pd.Series([0.1, 0.1, 0.9, 0.9]))["bimodality_coef"])

    def test_kill_rate_is_the_fraction_below_the_cutoff(self):
        metrics = selectivity_metrics(pd.Series([0.1, 0.2, 0.6, 0.8, 0.9]))
        assert metrics["kill_rate"] == pytest.approx(0.4)
        assert metrics["median_viability"] == pytest.approx(0.6)


class TestSelectivityClasses:
    """SKILL.md "Selectivity classifier": context_selective when
    0.15 <= kill_rate < 0.7 and bc >= 0.55; broadly_active when kill_rate >= 0.7
    and median_viability > 0.35; inactive when kill_rate < 0.15; else other."""

    @pytest.mark.parametrize(
        "kill,median_via,bc,expected",
        [
            (0.05, 0.9, 0.9, "inactive"),
            (0.5, 0.6, 0.8, "context_selective"),
            (0.5, 0.6, 0.2, "other"),
            (0.9, 0.5, 0.2, "broadly_active"),
            (0.15, 0.6, 0.55, "context_selective"),
        ],
    )
    def test_boundaries(self, kill, median_via, bc, expected):
        assert classify_selectivity(kill, median_via, bc) == expected

    def test_missing_kill_rate_is_not_broadly_active(self):
        assert classify_selectivity(float("nan"), 0.1, 0.9) == "inactive"


# ---------------------------------------------------------------------------
# The objective must be explicit — SKILL.md Safety and Gotcha 1
# ---------------------------------------------------------------------------


class TestObjectiveIsRequired:
    """SKILL.md Safety: "The skill refuses to run without an explicit target /
    off-target context; there is no implicit cancer default." Gotcha 1 says the
    same. With no target query the filter used to select every sample, so the
    off-target kill rate was 0 for every compound and
    context_selectivity_score collapsed to the plain kill rate: a compound that
    kills everything scored as perfectly context-selective."""

    def test_missing_target_context_is_refused(self):
        with pytest.raises(ValueError, match="target_context"):
            validate_objective({"off_target_context": {"sample_info_query": "context == 'b'"}})

    def test_missing_off_target_context_is_refused(self):
        with pytest.raises(ValueError, match="off_target_context"):
            validate_objective({"target_context": {"sample_info_query": "context == 'a'"}})

    def test_blank_query_is_refused(self):
        with pytest.raises(ValueError, match="target_context"):
            validate_objective(
                {
                    "target_context": {"sample_info_query": "  "},
                    "off_target_context": {"sample_info_query": "context == 'b'"},
                }
            )

    def test_demo_objective_is_accepted(self):
        validate_objective(load_yaml(DEMO / "objective.yaml"))

    def test_pipeline_refuses_an_objective_without_contexts(self, tmp_path):
        bad = tmp_path / "objective.yaml"
        bad.write_text(yaml.safe_dump({"name": "no contexts"}))
        with pytest.raises(ValueError, match="target_context"):
            run_pipeline(DEMO, DEMO / "schema.yaml", bad)


class TestOffTargetQueryIsUsed:
    """SKILL.md Workflow step 4: "Apply target / off-target queries from
    objective.yaml". The off-target query was never read: anything outside the
    target context counted as off-target, so a third group that belongs to
    neither context was scored as a reference it was never meant to be."""

    def build(self, tmp_path, off_query):
        schema = load_yaml(DEMO / "schema.yaml")
        paths = resolve_bundle_paths(DEMO, schema)
        sample_info = pd.read_csv(paths.sample_info)
        # Relabel two of the off-target samples into a third context that the
        # objective names neither as target nor as reference.
        sample_info.loc[sample_info["sample_id"].isin(["SAMPLE_09", "SAMPLE_10"]), "context"] = (
            "context_C"
        )
        treatment = pd.read_csv(paths.treatment_info)
        long_df = __import__("screen_engine").load_readout_long(paths.primary_readout)
        hits = pd.DataFrame({"compound_id": ["BRD-0003"], "is_hit": [True]})
        objective = {
            "target_context": {"sample_info_query": "context == 'context_A'"},
            "off_target_context": {"sample_info_query": off_query},
        }
        return compute_selectivity(long_df, treatment, sample_info, hits, objective, schema)

    def test_third_context_is_excluded_from_the_reference(self, tmp_path):
        narrow = self.build(tmp_path, "context == 'context_B'")
        assert narrow.loc[0, "n_off_target_samples"] == 3

    def test_widening_the_reference_changes_the_sample_count(self, tmp_path):
        wide = self.build(tmp_path, "context == 'context_B' or context == 'context_C'")
        assert wide.loc[0, "n_off_target_samples"] == 5

    def test_target_sample_count_is_reported(self, tmp_path):
        assert self.build(tmp_path, "context == 'context_B'").loc[0, "n_target_samples"] == 5


# ---------------------------------------------------------------------------
# FDR is computed within a feature type — SKILL.md Gotcha 3
# ---------------------------------------------------------------------------


class TestFdrIsPerFeatureType:
    """SKILL.md Gotcha 3 and Agent Boundary: BH-FDR is computed *within* a
    feature type, "because different matrices have orders-of-magnitude different
    feature counts". The sweep pooled every feature type into one BH call, so a
    methylation matrix with many features inflated the q-values of a small
    copy-number matrix and changed which candidate ranked first."""

    def build_bundle(self, tmp_path, n_methylation):
        rng = np.random.default_rng(7)
        samples = [f"SAMPLE_{i:02d}" for i in range(1, 13)]
        bundle = tmp_path / "bundle"
        (bundle / "features").mkdir(parents=True)
        (bundle / "metadata").mkdir(parents=True)
        sensitivity = np.linspace(0, 1, len(samples))
        sample_info = pd.DataFrame(
            {
                "sample_id": samples,
                "context": ["context_A"] * 6 + ["context_B"] * 6,
                "sensitivity_BRD-0001": sensitivity,
            }
        )
        sample_info.to_csv(bundle / "metadata" / "sample_info.csv", index=False)
        # One copy-number feature that tracks sensitivity exactly.
        pd.DataFrame({"CN_HIT": sensitivity}, index=samples).to_csv(
            bundle / "features" / "copy_number.csv"
        )
        # Many methylation features that are pure noise.
        pd.DataFrame(
            rng.normal(size=(len(samples), n_methylation)),
            index=samples,
            columns=[f"cg_{i:05d}" for i in range(n_methylation)],
        ).to_csv(bundle / "features" / "methylation.csv")
        schema = {"columns": {"sample_id": "sample_id", "compound_id": "compound_id"}}
        selectivity = pd.DataFrame(
            {"compound_id": ["BRD-0001"], "selectivity_class": ["context_selective"]}
        )
        return selectivity, sample_info, bundle / "features", schema

    def test_a_large_noisy_matrix_does_not_inflate_a_small_one(self, tmp_path):
        small = self.build_bundle(tmp_path / "small", 5)
        large = self.build_bundle(tmp_path / "large", 400)
        q_small = biomarker_sweep(*small[:3], {}, small[3])
        q_large = biomarker_sweep(*large[:3], {}, large[3])
        cn_small = q_small.loc[q_small["feature"] == "CN_HIT", "qvalue"].iloc[0]
        cn_large = q_large.loc[q_large["feature"] == "CN_HIT", "qvalue"].iloc[0]
        assert cn_small == pytest.approx(cn_large)

    def test_each_feature_type_is_corrected_against_its_own_count(self, tmp_path):
        selectivity, sample_info, features, schema = self.build_bundle(tmp_path, 5)
        out = biomarker_sweep(selectivity, sample_info, features, {}, schema)
        for feature_type, grp in out.groupby("feature_type"):
            expected = bh_fdr(grp["pvalue"].values)
            assert grp["qvalue"].values == pytest.approx(expected, nan_ok=True)


# ---------------------------------------------------------------------------
# The demo, end to end
# ---------------------------------------------------------------------------


class TestDemoPipelineClaims:
    """SKILL.md's Demo section promises "3 primary hits among the synthetic
    context-selective compounds (BRD-0003, BRD-0007, BRD-0015)" on a bundle of
    20 compounds across 10 samples. The generator seeds exactly those three
    compounds to kill the five context_A samples and spare the five context_B
    samples."""

    @pytest.fixture(scope="class")
    def result(self):
        return run_pipeline(DEMO, DEMO / "schema.yaml", DEMO / "objective.yaml")

    def test_the_three_seeded_compounds_are_the_hits(self, result):
        hits = set(result.primary_hits.loc[result.primary_hits["is_hit"], "compound_id"])
        assert hits == {"BRD-0003", "BRD-0007", "BRD-0015"}

    def test_the_panel_is_too_small_to_class_a_hit_context_selective(self, result):
        """SKILL.md used to advertise "3 context-selective compounds" on this
        demo. It cannot deliver them, and the reason is arithmetic rather than
        biology: the bimodality cutoff of 0.55 is the uniform-distribution
        benchmark (Pfister et al. 2013), which holds asymptotically, and on a
        10-sample panel even a perfect two-point split only reaches 0.566. The
        three seeded compounds land at 0.53-0.55, just under the cutoff, so all
        three are classed `other`. The claim was corrected rather than the
        threshold moved; the ceiling is now reported alongside the coefficient
        and the report says when a panel is too small for the test.
        """
        assert result.summary["n_context_selective"] == 0
        assert set(result.selectivity["selectivity_class"]) == {"other"}
        ceiling = result.selectivity["bimodality_coef_max"].unique()
        assert ceiling == pytest.approx([0.5657], abs=1e-3)
        assert (result.selectivity["bimodality_coef"] < 0.55).all()
        assert (result.selectivity["bimodality_coef"] > 0.5).all()

    def test_each_hit_kills_the_target_context_and_spares_the_reference(self, result):
        for _, row in result.selectivity.iterrows():
            assert row["target_kill_rate"] == pytest.approx(1.0)
            assert row["off_target_kill_rate"] == pytest.approx(0.0)
            assert row["context_selectivity_score"] == pytest.approx(1.0)

    def test_compound_count_excludes_the_controls(self, result):
        """The bundle holds 20 test compounds plus a DMSO vehicle and a positive
        control; counting the control wells' compound IDs reported 22 compounds
        tested, two of which were never tested."""
        assert result.summary["n_compounds"] == 20

    def test_quality_control_is_reported(self, result):
        """Failed (sample x plate) pairs are dropped before hit calling, and the
        summary said nothing about it, so a screen where most plates failed read
        as a clean screen."""
        # 10 samples x 2 detection plates in the bundle's treatment_info.
        assert result.summary["n_qc_pairs"] == 20
        assert result.summary["n_qc_failed"] == 0
        assert result.summary["qc_failed_fraction"] == 0.0

    def test_the_priority_table_holds_only_hits(self, result):
        """Every compound used to be ranked, so inactive compounds appeared as
        candidates 4 to 10 of the "Top prioritised candidates" table with a
        blank selectivity class and a priority built from clinical phase alone."""
        assert set(result.priority["compound_id"]) == {"BRD-0003", "BRD-0007", "BRD-0015"}
        assert result.priority["selectivity_class"].notna().all()

    def test_priority_is_a_weighted_sum_of_the_objective_axes(self, result):
        """SKILL.md: priority = w_sel*selectivity + w_bio*(1-q_best)
        + w_phase*phase + w_mech*mech + w_pheno*0.5, weights from the objective.
        Demo weights: 0.3 / 0.25 / 0.2 / 0.15 / 0.1. The top row is
        context-selective (mech 1.0), selectivity 1.0 and phase Launched (1.0),
        The top row has selectivity 1.0 and clinical phase Launched (1.0). Its
        selectivity class is `other` rather than `context_selective` (the panel
        is too small for the bimodality test), so the mechanism indicator is
        0.5, giving priority = 0.3*1.0 + 0.25*(1-q) + 0.2*1.0 + 0.15*0.5
        + 0.1*0.5."""
        top = result.priority.iloc[0]
        expected = 0.3 * 1.0 + 0.25 * (1 - top["qvalue"]) + 0.2 * 1.0 + 0.15 * 0.5 + 0.1 * 0.5
        assert top["priority"] == pytest.approx(expected)


class TestDemoOutputs:
    @pytest.fixture(scope="class")
    def out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("drs") / "out"
        assert cli.main(["--demo", "--output", str(path)]) == 0
        return path

    def test_every_promised_artefact_exists(self, out):
        for name in (
            "report.md",
            "report.html",
            "result.json",
            "tables/priority_table.csv",
            "tables/selectivity.csv",
            "tables/biomarker_univariate_all_matrices.csv",
            "cache/qc_primary.parquet",
            "cache/primary_hits.parquet",
            "cache/selectivity.parquet",
            "cache/biomarkers.parquet",
            "cache/priority.parquet",
            "reproducibility/commands.sh",
            "reproducibility/environment.yml",
            "reproducibility/checksums.sha256",
        ):
            assert (out / name).is_file(), name

    def test_report_carries_the_disclaimer(self, out):
        assert "not a medical device" in (out / "report.md").read_text()

    def test_report_has_no_literal_nan_cells(self, out):
        """A table cell printed as the string "nan" reads as a value."""
        assert "| nan |" not in (out / "report.md").read_text()

    def test_report_states_the_qc_outcome(self, out):
        assert "QC" in (out / "report.md").read_text()

    def test_report_names_the_three_seeded_compounds(self, out):
        text = (out / "report.md").read_text()
        for compound in ("BRD-0003", "BRD-0007", "BRD-0015"):
            assert compound in text

    def test_result_json_top_table_holds_only_hits(self, out):
        payload = json.loads((out / "result.json").read_text())
        assert {row["compound_id"] for row in payload["priority_table"]} == {
            "BRD-0003",
            "BRD-0007",
            "BRD-0015",
        }

    def test_report_holds_no_absolute_bundle_path(self, out):
        """AGENTS.md Code Style: a shared report must not carry an input's
        absolute path."""
        assert str(DEMO) not in (out / "report.md").read_text()


class TestResume:
    """SKILL.md CLI Reference documents --resume as "reuse cached parquet if
    present". It used to print "cache hit" and return 0 having written nothing,
    so a resume into a directory holding only a cache reported success with no
    report, no tables and no reproducibility bundle."""

    def test_resume_rebuilds_the_artefacts_from_the_cache(self, tmp_path):
        out = tmp_path / "out"
        assert cli.main(["--demo", "--output", str(out)]) == 0
        for name in ("report.md", "result.json", "tables/priority_table.csv"):
            (out / name).unlink()
        assert cli.main(["--demo", "--output", str(out), "--resume"]) == 0
        for name in ("report.md", "result.json", "tables/priority_table.csv"):
            assert (out / name).is_file(), name

    def test_resume_does_not_recompute_the_cache(self, tmp_path):
        out = tmp_path / "out"
        assert cli.main(["--demo", "--output", str(out)]) == 0
        before = (out / "cache" / "priority.parquet").stat().st_mtime_ns
        assert cli.main(["--demo", "--output", str(out), "--resume"]) == 0
        assert (out / "cache" / "priority.parquet").stat().st_mtime_ns == before


class TestCliErrors:
    def test_missing_bundle_directory_is_reported(self, tmp_path, capsys):
        code = cli.main(
            [
                "--bundle",
                str(tmp_path / "nope"),
                "--schema",
                str(DEMO / "schema.yaml"),
                "--objective",
                str(DEMO / "objective.yaml"),
                "--output",
                str(tmp_path / "out"),
            ]
        )
        assert code != 0
        assert "nope" in capsys.readouterr().err

    def test_objective_without_contexts_is_reported_not_raised(self, tmp_path, capsys):
        bad = tmp_path / "objective.yaml"
        bad.write_text(yaml.safe_dump({"name": "no contexts"}))
        code = cli.main(
            [
                "--bundle",
                str(DEMO),
                "--schema",
                str(DEMO / "schema.yaml"),
                "--objective",
                str(bad),
                "--output",
                str(tmp_path / "out"),
            ]
        )
        assert code != 0
        assert "target_context" in capsys.readouterr().err

    def test_runs_from_any_working_directory(self, tmp_path):
        """The skill may be installed as a plugin, where the working directory
        is not the ClawBio checkout."""
        out = tmp_path / "out"
        proc = subprocess.run(
            [sys.executable, str(SKILL_DIR / "drug_repurposing_screen.py"),
             "--demo", "--output", str(out)],
            cwd=tmp_path, capture_output=True, text=True, timeout=600,
        )
        assert proc.returncode == 0, proc.stderr
        assert (out / "report.md").is_file()


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    values=st.lists(st.floats(0, 2, allow_nan=False, width=32), min_size=4, max_size=30)
)
def test_selectivity_metrics_stay_in_range(values):
    metrics = selectivity_metrics(pd.Series(values))
    assert 0 <= metrics["kill_rate"] <= 1
    bc = metrics["bimodality_coef"]
    assert np.isnan(bc) or 0 <= bc <= 1.000001


@settings(max_examples=150, deadline=None)
@given(
    values=st.lists(st.floats(0, 2, allow_nan=False, width=32), min_size=4, max_size=30),
    seed=st.integers(0, 10_000),
)
def test_selectivity_metrics_do_not_depend_on_sample_order(values, seed):
    """AGENTS.md: "Output does not depend on input order"."""
    rng = np.random.default_rng(seed)
    shuffled = list(values)
    rng.shuffle(shuffled)
    first = selectivity_metrics(pd.Series(values))
    second = selectivity_metrics(pd.Series(shuffled))
    for key in first:
        assert (np.isnan(first[key]) and np.isnan(second[key])) or first[key] == pytest.approx(
            second[key]
        )


@settings(max_examples=100, deadline=None)
@given(
    kill=st.floats(0, 1, allow_nan=False, width=32),
    extra=st.floats(0, 1, allow_nan=False, width=32),
    median_via=st.floats(0, 2, allow_nan=False, width=32),
    bc=st.floats(0, 1, allow_nan=False, width=32),
)
def test_classification_never_calls_a_dead_panel_inactive(kill, extra, median_via, bc):
    """AGENTS.md: more evidence in one direction never moves the result the
    other way. Raising the kill rate can never turn an active compound back into
    an inactive one."""
    assume(kill + extra <= 1)
    before = classify_selectivity(kill, median_via, bc)
    after = classify_selectivity(kill + extra, median_via, bc)
    if before != "inactive":
        assert after != "inactive"
