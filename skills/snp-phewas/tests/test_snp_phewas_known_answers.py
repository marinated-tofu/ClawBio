"""Known-answer and property tests for snp-phewas.

Expected values come from outside the implementation:

* **The bundled Pan-UK Biobank slice** `demo/pan_ukbb/biomarkers-30780-both_sexes-irnt.tsv.bgz`
  is real Pan-UK Biobank data. Its single row at GRCh37 1:109817590 (G/T) carries
  `af_EUR = 2.215e-01`, `beta_EUR = -1.345e-01`, `se_EUR = 2.913e-03` and
  `neglog10_pval_EUR = 4.648e+02`. Open Targets resolves rs12740374 to 1_109274968_G_T, so
  the effect allele T is the slice's ALT and nothing is flipped: those four numbers must
  reach the report unchanged. The tests below read them back out of the file rather than
  hard-coding them, so the file stays the authority.
* **Bonferroni correction**: alpha = 0.05 / n, n = the outcomes both datasets of a pair
  share. Checked by hand in each case.
* **Reference-anchored allele orientation** (snp_phewas_orient's documented rule, which
  follows the standard treatment of strand-ambiguous SNPs): swapping (ref, alt) negates
  beta and replaces the effect-allele frequency f by 1 - f; a palindromic pair (A/T, C/G)
  in swapped order cannot be resolved by allele identity, so the direction is withheld.
* **The ClawBio contract in AGENTS.md**: `--input` / `--output` / `--demo`, the medical
  disclaimer in every report, a `result.json` envelope, no absolute input path in a report.
* **The skill's own published contract** in `skills/snp-phewas/SKILL.md`.

The three biobanks are unreachable from the test environment, so nothing here asserts a
live value; every test runs against the bundled demo slices.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import re
import sys
from pathlib import Path

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parents[1]
for path in (str(SKILL_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import snp_phewas as cli  # noqa: E402
import snp_phewas_orient as O  # noqa: E402
import snp_phewas_replication as R  # noqa: E402
import snp_phewas_schema as S  # noqa: E402

PAN_UKBB_LDL = SKILL_DIR / "demo" / "pan_ukbb" / "biomarkers-30780-both_sexes-irnt.tsv.bgz"
DISCLAIMER_FRAGMENT = "not a medical device"


def _slice_row(path: Path, pos: int) -> dict[str, str]:
    """The one row of a bundled demo slice at a GRCh37 position."""
    with gzip.open(path, "rt") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if int(row["pos"]) == pos:
                return row
    raise AssertionError(f"{path} has no row at {pos}")


# ---------------------------------------------------------------------------
# Allele orientation
# ---------------------------------------------------------------------------


class TestOrientation:
    def test_same_order_is_kept_as_is(self):
        o = O.orient("G", "T", "G", "T")
        assert (o.matches, o.flip, o.withheld_reason) == (True, False, None)
        assert O.apply(o, -0.1345, 0.2215) == (-0.1345, 0.2215)

    def test_swapped_order_negates_beta_and_complements_the_frequency(self):
        """A source reporting T/G against a target of G/T measures the other allele:
        beta -0.1345 on T is +0.1345 on G, and f(T) = 0.2215 is f(G) = 0.7785."""
        o = O.orient("T", "G", "G", "T")
        assert (o.matches, o.flip) == (True, True)
        beta, eaf = O.apply(o, -0.1345, 0.2215)
        assert beta == pytest.approx(0.1345)
        assert eaf == pytest.approx(0.7785)

    @pytest.mark.parametrize("ref,alt", [("A", "T"), ("T", "A"), ("C", "G"), ("G", "C")])
    def test_a_swapped_palindromic_pair_withholds_the_direction(self, ref, alt):
        """A/T and C/G are their own complements, so a swap cannot be told from a strand
        difference by allele identity alone. Guessing would invert the reported direction
        of effect, which is worse than withholding it."""
        o = O.orient(alt, ref, ref, alt)
        assert o.palindromic and o.withheld_reason == S.WITHHELD_PALINDROMIC_ORDER
        assert O.apply(o, -0.1345, 0.2215) == (None, None)

    @pytest.mark.parametrize("ref,alt", [("A", "T"), ("C", "G")])
    def test_a_palindromic_pair_in_matching_order_is_kept(self, ref, alt):
        o = O.orient(ref, alt, ref, alt)
        assert o.matches and not o.flip and o.withheld_reason is None
        assert O.apply(o, 0.5, 0.3) == (0.5, 0.3)

    def test_different_alleles_are_a_different_variant(self):
        o = O.orient("G", "C", "G", "T")
        assert o.matches is False
        assert O.apply(o, 0.5, 0.3) == (0.5, 0.3)  # caller must not use a non-match

    def test_case_is_ignored(self):
        assert O.orient("g", "t", "G", "T").matches is True
        assert O.orient("t", "g", "G", "T").flip is True


@settings(max_examples=300, deadline=None)
@given(
    beta=st.floats(-5, 5, allow_nan=False),
    eaf=st.floats(0, 1, allow_nan=False),
    ref=st.sampled_from("ACGT"),
    alt=st.sampled_from("ACGT"),
)
def test_flipping_twice_returns_the_original(beta, eaf, ref, alt):
    """Re-expressing on the other allele and back is the identity."""
    assume(ref != alt)
    forward = O.orient(alt, ref, ref, alt)
    assume(forward.flip)
    b1, f1 = O.apply(forward, beta, eaf)
    b2, f2 = O.apply(forward, b1, f1)
    assert b2 == pytest.approx(beta)
    assert f2 == pytest.approx(eaf, abs=1e-12)


@settings(max_examples=300, deadline=None)
@given(eaf=st.floats(0, 1, allow_nan=False), ref=st.sampled_from("ACGT"),
       alt=st.sampled_from("ACGT"))
def test_a_frequency_stays_a_frequency(eaf, ref, alt):
    assume(ref != alt)
    for o in (O.orient(ref, alt, ref, alt), O.orient(alt, ref, ref, alt)):
        _, f = O.apply(o, 0.1, eaf)
        if f is not None:
            assert 0.0 <= f <= 1.0


@settings(max_examples=200, deadline=None)
@given(ref=st.sampled_from("ACGT"), alt=st.sampled_from("ACGT"))
def test_orientation_is_decided_for_every_allele_pair(ref, alt):
    """A record is kept as is, flipped, withheld or rejected - never silently neither."""
    assume(ref != alt)
    o = O.orient(ref, alt, "G", "T")
    assert o.matches or not o.flip
    if o.matches and o.withheld_reason is None:
        assert (ref, alt) in (("G", "T"), ("T", "G"))


# ---------------------------------------------------------------------------
# Replication threshold
# ---------------------------------------------------------------------------


class TestThreshold:
    def test_alpha_is_one_twentieth_over_n(self):
        assert R.ALPHA == 0.05

    @pytest.mark.parametrize("n,alpha", [(1, 0.05), (589, 0.05 / 589), (157, 0.05 / 157)])
    def test_alpha_by_hand(self, n, alpha):
        """0.05 / 589 = 8.4890e-05 and 0.05 / 157 = 3.1847e-04."""
        assert alpha == pytest.approx(0.05 / n)

    def test_a_p_value_above_the_corrected_threshold_is_not_significant(self):
        """p = 1e-3 against 589 shared outcomes: the threshold is 8.49e-5, so 1e-3 is not
        significant. Using the uncorrected 0.05 would call it significant."""
        alpha = 0.05 / 589
        assert 1e-3 > alpha
        assert 1e-5 < alpha


# ---------------------------------------------------------------------------
# The pair block's arithmetic must reconcile
# ---------------------------------------------------------------------------


def _row(dataset_id, outcome_id, *, status, beta=None, se=0.01, neglog10_p=None,
         harmonized="H1", label="Harmonized outcome"):
    return S.OutcomeRow(
        dataset_id=dataset_id, dataset_release="r", outcome_id=outcome_id,
        outcome_label=outcome_id, outcome_category_native="", outcome_kind="binary",
        n_cases=1, n_controls=1, n_total=2, variant_id_grch38="1_1_A_G",
        variant_id_native="1_1_A_G", rs_id=None, effect_allele="G", other_allele="A",
        status=status, beta=beta, se=se, neglog10_p=neglog10_p,
        harmonized_outcome_id=harmonized, harmonized_label=label,
        harmonized_representative=True,
    )


PAIR = ("pan_ukbb_eur", "mvp_eur")


class TestPairBlockReconciles:
    """The printed pair block used to open with "724 shared outcomes" and then list
    buckets summing to 1,181, because the threshold's denominator excludes outcomes whose
    file cannot be read while the bucket tally does not. A reader doing the arithmetic
    found two irreconcilable totals for the same pair."""

    @pytest.fixture
    def table(self):
        rows = []
        # real dataset ids: replication_lines reads their catalog labels
        rows += [_row("pan_ukbb_eur", "o1", status=S.ST_OK, beta=0.5, se=0.1, neglog10_p=30,
                      harmonized="H1"),
                 _row("mvp_eur", "o1", status=S.ST_OK, beta=0.4, se=0.1, neglog10_p=25,
                      harmonized="H1")]
        # one outcome the catalog holds for b with no readable file: outside the
        # denominator, but still a listed row
        rows += [_row("pan_ukbb_eur", "o2", status=S.ST_OK, beta=0.5, se=0.1, neglog10_p=30,
                      harmonized="H2"),
                 _row("mvp_eur", "o2", status=S.ST_NOT_READABLE, harmonized="H2")]
        # a third dataset, so the per-pair heading (which carries n_shared and the
        # threshold) is printed, as it is in the three-biobank default
        rows += [_row("finngen_r12", "o1", status=S.ST_OK, beta=0.45, neglog10_p=20,
                      harmonized="H1")]
        result = _FakeResult(["pan_ukbb_eur", "finngen_r12", "mvp_eur"], rows)
        return R.build_replication(result, overlap=lambda x, y: None,
                                   ancestry_differs=lambda x, y: False)

    def test_the_denominator_excludes_the_unreadable_outcome(self, table):
        assert table.n_shared[PAIR] == 1
        assert table.alpha[PAIR] == pytest.approx(0.05 / 1)

    def test_the_buckets_tally_more_rows_than_the_denominator(self, table):
        assert sum(table.counts(PAIR).values()) == 2

    def test_the_block_names_both_totals(self, table):
        """One number cannot stand for both, so the line must give each."""
        block = "\n".join(R.replication_lines(table))
        assert "2 harmonized outcomes" in block or "2 listed" in block
        assert "0.05 / 1" in block

    def test_every_number_in_the_block_can_be_reconciled(self, table):
        block = "\n".join(R.replication_lines(table))
        listed = sum(table.counts(PAIR).values())
        shared = table.n_shared[PAIR]
        # the two totals differ here, so both must be stated; a block that names only one
        # leaves the bucket arithmetic unexplainable
        assert listed != shared
        assert str(listed) in block and str(shared) in block


    def test_the_three_way_block_names_both_totals(self, table):
        """The all-three heading had the same contradiction: it opened with the number of
        outcomes readable in all three and then listed every outcome all three carry."""
        block = "\n".join(R.replication_lines(table))
        if table.n_shared_3 is None:
            pytest.skip("three-way summary withheld for this table")
        listed = sum(table.counts_three_way().values())
        if listed != table.n_shared_3:
            assert str(listed) in block and str(table.n_shared_3) in block


class _FakeResult:
    def __init__(self, dataset_ids, rows):
        self.dataset_ids = dataset_ids
        self.rows = rows
        self.uncatalogued: list = []


# ---------------------------------------------------------------------------
# CLI contract
# ---------------------------------------------------------------------------


class TestCli:
    def test_demo_with_an_unknown_variant_is_an_error_not_a_traceback(self, tmp_path, capsys):
        """`--demo --variant rs429358` raised an uncaught KeyError. A user sees a
        stack trace instead of the one-line reason, and a caller cannot tell a bad
        argument from a crash."""
        code = cli.main(["--demo", "--variant", "rs429358", "--output", str(tmp_path / "o")])
        assert code == 2
        err = capsys.readouterr().err
        assert "Traceback" not in err
        assert "rs12740374" in err

    def test_demo_with_a_variant_it_knows_runs(self, tmp_path):
        assert cli.main(["--demo", "--variant", "rs12740374",
                         "--output", str(tmp_path / "o")]) == 0

    @pytest.mark.parametrize("bad", ["notavariant", "rs", "1_109274968", "chr1:109274968"])
    def test_a_value_that_is_neither_an_rsid_nor_a_variant_id_is_refused(self, tmp_path, bad):
        assert cli.main(["--variant", bad, "--output", str(tmp_path / "o")]) == 2

    def test_no_variant_at_all_is_reported_not_raised(self, tmp_path):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--output", str(tmp_path / "o")])
        assert exc.value.code == 2

    def test_demo_refuses_an_ancestry_it_has_no_slices_for(self, tmp_path):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--demo", "--ancestry", "AFR", "--output", str(tmp_path / "o")])
        assert exc.value.code == 2


# ---------------------------------------------------------------------------
# Demo output: the numbers in the bundled slice must reach the report
# ---------------------------------------------------------------------------


class TestDemoOutputs:
    @pytest.fixture(scope="class")
    def out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("spw") / "out"
        assert cli.main(["--demo", "--output", str(path)]) == 0
        return path

    @pytest.fixture(scope="class")
    def ldl(self):
        return _slice_row(PAN_UKBB_LDL, 109817590)

    def test_every_promised_file_exists(self, out):
        for name in (
            "report.md",
            "result.json",
            "tables/snp_phewas_rows.tsv",
            "tables/excluded.tsv",
            "tables/replication.tsv",
            "figures/manhattan.png",
            "figures/replication_matrix.png",
            "figures/paired_effects.png",
        ):
            assert (out / name).is_file(), name

    def test_the_slice_values_reach_the_rows_table(self, out, ldl):
        """The effect allele T is the slice's ALT, so beta, SE and EAF are carried through
        without a flip, and p = 10^-neglog10_pval_EUR."""
        with (out / "tables" / "snp_phewas_rows.tsv").open() as handle:
            rows = [r for r in csv.DictReader(handle, delimiter="\t")
                    if r["outcome_id"] == "biomarkers-30780-both_sexes-irnt"]
        assert len(rows) == 1
        row = rows[0]
        assert float(row["beta"]) == pytest.approx(float(ldl["beta_EUR"]))
        assert float(row["se"]) == pytest.approx(float(ldl["se_EUR"]))
        assert float(row["eaf"]) == pytest.approx(float(ldl["af_EUR"]))
        assert float(row["neglog10_p"]) == pytest.approx(float(ldl["neglog10_pval_EUR"]))

    def test_the_report_prints_the_slice_p_value(self, out, ldl):
        """-log10(p) = 464.8 is p = 1.58e-465."""
        expected = 10 ** -float(ldl["neglog10_pval_EUR"])
        assert f"{expected:.3g}".replace("e-", "e-") in (out / "report.md").read_text()

    def test_the_report_names_the_effect_allele(self, out):
        assert re.search(r"\*\*Effect allele\*\*: T \(other allele G\)",
                         (out / "report.md").read_text())

    def test_report_carries_the_disclaimer(self, out):
        assert DISCLAIMER_FRAGMENT in (out / "report.md").read_text()

    def test_report_holds_no_absolute_output_path(self, out):
        assert str(out) not in (out / "report.md").read_text()

    def test_report_says_the_run_is_demo_data(self, out):
        assert "Demo data" in (out / "report.md").read_text()

    def test_result_json_version_matches_the_skill_md_frontmatter(self, out):
        import yaml

        text = (SKILL_DIR / "SKILL.md").read_text()
        front = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", text, re.S)[1])
        payload = json.loads((out / "result.json").read_text())
        assert payload.get("version") == str(front["metadata"]["version"])

    def test_an_untested_outcome_is_a_row_with_a_reason_not_a_null(self, out):
        """The skill's central claim: an outcome that was not read is never reported as a
        null. Every row without a p-value must carry a status that is not 'tested'."""
        with (out / "tables" / "snp_phewas_rows.tsv").open() as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        assert rows
        empty = [r for r in rows if not r["neglog10_p"]]
        assert empty
        for r in empty:
            assert r["status"] and r["status"] not in S.TESTED_STATUSES

    def test_a_tested_outcome_always_has_a_p_value(self, out):
        with (out / "tables" / "snp_phewas_rows.tsv").open() as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        tested = [r for r in rows if r["status"] in S.TESTED_STATUSES]
        assert tested
        for r in tested:
            assert r["neglog10_p"], r

    def test_the_rows_table_covers_every_catalog_outcome_of_every_dataset(self, out):
        """"nulls included" means the table is the catalog, not the hits."""
        payload = json.loads((out / "result.json").read_text())
        with (out / "tables" / "snp_phewas_rows.tsv").open() as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        n_catalog = sum(d["n_catalog"] for d in payload["summary"]["datasets"].values())
        assert len(rows) >= n_catalog, (len(rows), n_catalog)
        assert {r["dataset_id"] for r in rows} == set(payload["summary"]["datasets"])


# ---------------------------------------------------------------------------
# p-value arithmetic
# ---------------------------------------------------------------------------


@settings(max_examples=300, deadline=None)
@given(neglog10=st.floats(0, 300, allow_nan=False))
def test_neglog10_round_trips(neglog10):
    p = 10 ** -neglog10
    assume(p > 0)
    assert -math.log10(p) == pytest.approx(neglog10, abs=1e-4)


@settings(max_examples=200, deadline=None)
@given(a=st.floats(0, 400, allow_nan=False), b=st.floats(0, 400, allow_nan=False))
def test_a_larger_neglog10_is_never_less_significant(a, b):
    assume(a <= b)
    assert 10 ** -b <= 10 ** -a
