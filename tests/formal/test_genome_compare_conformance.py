"""Check genome-compare against the Lean model of its IBS and ancestry decisions.

formal/lean/ClawBio/GenomeCompare/ holds a Lean mirror of `_ibs_at_site`, of the
aggregation `compute_ibs` performs over the overlapping rsIDs, of
`_interpret_ibs` and of `_count_alt_alleles`. Rules.lean proves the rules the
mirror keeps, and formal/genome-compare/expected.generated.json carries every
input of the three modelled spaces with the decision expected for it.

The file is written by formal/scripts/export_genome_compare.py, which restates
the rules against constants read out of the shipped module, and checked against
the Lean model by `lake env lean --run ../scripts/genome_compare_table.lean
--check`. This test replays every row against the real Python. It needs no Lean,
so CI runs it on every PR; the proofs run in their own job. A mismatch means two
of the three have drifted apart, and whichever is wrong, the set can no longer
be trusted. See formal/README.md.

The EM admixture in `estimate_ancestry` is deliberately not modelled and is not
checked here: it is float throughout and has no exact integer counterpart, and
`formal/audits/clinical-variant-skills.md` finding 3 is a live, unfixed defect
in it.
"""

from __future__ import annotations

import importlib.util
import json
import re
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "genome-compare" / "genome_compare.py"
EXPECTED = ROOT / "formal" / "genome-compare" / "expected.generated.json"
SCALE = 10_000


def load_module():
    spec = importlib.util.spec_from_file_location("genome_compare", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
IBS_ROWS = [r for r in ROWS if r["space"] == "ibs"]
COUNT_ROWS = [r for r in ROWS if r["space"] == "count_alt"]
INTERPRET_ROWS = [r for r in ROWS if r["space"] == "interpret"]


def test_the_table_is_the_whole_modelled_space():
    """Sizes match `inputCount`, and no row is duplicated."""
    assert len(IBS_ROWS) == 400  # 20 calls x 20 calls
    assert len(COUNT_ROWS) == 192  # 16 diploid calls x 12 ref/alt pairs
    assert len(INTERPRET_ROWS) == 91
    assert len({(r["geno_a"], r["geno_b"]) for r in IBS_ROWS}) == len(IBS_ROWS)
    assert len({(r["geno"], r["ref"], r["alt"]) for r in COUNT_ROWS}) == len(COUNT_ROWS)
    assert len({(r["total_ibs"], r["n_overlap"]) for r in INTERPRET_ROWS}) == len(INTERPRET_ROWS)


def test_the_exported_reference_table_is_the_shipped_one():
    """`Reference.lean` is generated from IBS_REFERENCE; nothing is retyped."""
    exported = [(r["relationship"], r["ibs"] * SCALE) for r in MODULE.IBS_REFERENCE]
    assert all(abs(v - round(v)) < 1e-6 for _, v in exported)
    assert [(n, int(round(v))) for n, v in exported] == [
        ("Identical twins / same person", 10000),
        ("Parent-child", 8500),
        ("Full siblings", 8200),
        ("Half-siblings", 7800),
        ("First cousins", 7600),
        ("Unrelated, same population", 7350),
        ("European vs South Asian", 7200),
        ("European vs East Asian", 7100),
        ("European vs African", 6950),
        ("African vs East Asian", 6800),
    ]


# --------------------------------------------------------------------------- #
# 1. `_ibs_at_site`
# --------------------------------------------------------------------------- #


def test_python_matches_model_on_every_pair_of_calls():
    """The real `_ibs_at_site` agrees with the model on all 400 pairs.

    One test over the whole space, so a failure names every pair it disagrees
    on rather than only the first.
    """
    mismatches = []
    for row in IBS_ROWS:
        got = MODULE._ibs_at_site(row["geno_a"], row["geno_b"])
        if got != row["ibs"]:
            mismatches.append(f"{row['geno_a']}/{row['geno_b']}: model {row['ibs']} != code {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_the_uncomparable_rows_are_exactly_the_ploidy_disagreements():
    """`mixedPloidyIsNotComparable`: 128 of the 400 pairs, and they are the
    mixed ones. Without this the refusal half of the model could go quiet."""
    uncomparable = [r for r in IBS_ROWS if r["ibs"] is None]
    assert len(uncomparable) == 128
    for row in uncomparable:
        assert (len(row["geno_a"]) == 1) != (len(row["geno_b"]) == 1), row


def test_allele_sharing_is_symmetric_in_the_real_code():
    """`ibsIsSymmetric`, restated against the shipped function."""
    for row in IBS_ROWS:
        assert MODULE._ibs_at_site(row["geno_a"], row["geno_b"]) == MODULE._ibs_at_site(
            row["geno_b"], row["geno_a"]
        ), row


def test_allele_sharing_never_exceeds_two_in_the_real_code():
    """`ibsNeverExceedsTwo`, restated against the shipped function."""
    for row in IBS_ROWS:
        got = MODULE._ibs_at_site(row["geno_a"], row["geno_b"])
        if got is not None:
            assert 0 <= got <= 2, row


def test_compute_ibs_drops_the_uncomparable_sites_and_counts_the_rest():
    """`uncomparableSiteIsDropped` and `comparableSiteIsCounted`, through the
    real aggregation: one rsID per row, so `n_overlap` is 1 exactly when the row
    is comparable and the total is that row's own count."""
    for row in IBS_ROWS:
        score, n_overlap, n_concordant, per_chrom = MODULE.compute_ibs(
            {"rs1": row["geno_a"]}, {"rs1": row["geno_b"]}
        )
        if row["ibs"] is None:
            assert (score, n_overlap, n_concordant, per_chrom) == (None, 0, 0, {}), row
        else:
            assert n_overlap == 1, row
            assert score == row["ibs"] / 2, row
            assert n_concordant == (1 if row["ibs"] == 2 else 0), row


def test_no_shared_rsid_gives_no_score():
    """`noOverlapNamesNoRelationship`, at the aggregation: an IBS of 0.0 over no
    overlap used to fall through the whole reference table."""
    assert MODULE.compute_ibs({"rs1": "AA"}, {"rs2": "AA"}) == (None, 0, 0, {})


# --------------------------------------------------------------------------- #
# 2. `_count_alt_alleles`
# --------------------------------------------------------------------------- #


def test_python_matches_model_on_every_genotype_and_annotation():
    """The real `_count_alt_alleles` agrees with the model on all 192 inputs."""
    mismatches = []
    for row in COUNT_ROWS:
        got = MODULE._count_alt_alleles(row["geno"], row["ref"], row["alt"])
        if got != row["dosage"]:
            mismatches.append(
                f"{row['geno']} ref={row['ref']} alt={row['alt']}: "
                f"model {row['dosage']} != code {got}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_a_palindromic_site_is_never_resolved_by_the_real_code():
    """`palindromicIsNeverResolved`: 64 of the 192 inputs, all refused."""
    complement = {"A": "T", "T": "A", "C": "G", "G": "C"}
    palindromic = [r for r in COUNT_ROWS if complement[r["ref"]] == r["alt"]]
    assert len(palindromic) == 64
    for row in palindromic:
        assert MODULE._count_alt_alleles(row["geno"], row["ref"], row["alt"]) is None, row


def test_a_dosage_is_never_credited_with_an_allele_the_site_does_not_carry():
    """`dosageComesFromOneStrandReading`, restated against the shipped function.

    Where a dosage comes out, both of the call's alleles belong to one reading of
    the site and the dosage counts that reading's alt allele. 64 of the 192
    inputs resolve; 32 on the call's own strand and 32 only after complementing,
    so neither branch is dead.
    """
    complement = {"A": "T", "T": "A", "C": "G", "G": "C"}
    direct = complemented = 0
    for row in COUNT_ROWS:
        got = MODULE._count_alt_alleles(row["geno"], row["ref"], row["alt"])
        if got is None:
            continue
        alleles = [row["geno"][0], row["geno"][1]]
        ref, alt = row["ref"], row["alt"]
        on_own = all(a in (ref, alt) for a in alleles)
        on_other = all(a in (complement[ref], complement[alt]) for a in alleles)
        assert on_own or on_other, row
        if on_own:
            assert got == alleles.count(alt), row
            direct += 1
        else:
            assert got == alleles.count(complement[alt]), row
            complemented += 1
        assert 0 <= got <= 2, row
    assert (direct, complemented) == (32, 32)


def test_a_haploid_call_carries_no_dosage():
    """`haploidCallIsNotResolved`: the `len(geno) < 2` branch."""
    for base in "ACGT":
        for ref in "ACGT":
            for alt in "ACGT":
                assert MODULE._count_alt_alleles(base, ref, alt) is None


def test_the_shipped_aims_panel_has_no_malformed_annotation():
    """`dosageComesFromOneStrandReadingEverywhere` assumes `ref != alt`.

    That hypothesis is only honest if no shipped marker has `ref == alt`, so it
    is checked here against the panel the skill actually loads rather than left
    as an assumption in a proof.
    """
    markers, _ = MODULE.load_aims_panel(MODULE.AIMS_PANEL_FILE)
    assert markers
    bad = [m for m in markers if m.get("ref", "").upper() == m.get("alt", "").upper()]
    assert bad == [], bad
    pairs = {(m["ref"].upper(), m["alt"].upper()) for m in markers}
    assert all(r in "ACGT" and a in "ACGT" for r, a in pairs), sorted(pairs)
    # The palindromic skip is live on this panel, not a dead branch.
    complement = {"A": "T", "T": "A", "C": "G", "G": "C"}
    assert any(complement[r] == a for r, a in pairs), sorted(pairs)


# --------------------------------------------------------------------------- #
# 3. `_interpret_ibs`
# --------------------------------------------------------------------------- #

_CONSISTENT = re.compile(r"is consistent with \*\*(?P<r>[^*]+)\*\*")
_BETWEEN = re.compile(r"falls between \*\*(?P<lower>[^*]+)\*\* \([^)]*\) and \*\*(?P<upper>[^*]+)\*\*")
_BELOW = re.compile(r"is below typical \*\*(?P<r>[^*]+)\*\*")


def classify(text: str) -> dict:
    """The structure of the sentence `_interpret_ibs` returns.

    The model answers with an `Interpretation`; the Python answers with a
    sentence. This reads the sentence back into the same shape so every field of
    the decision is compared, not a substring of it.
    """
    if "No relationship is named" in text:
        return {"kind": "insufficient_sites", "relationship": None, "upper": None}
    if (m := _CONSISTENT.search(text)) is not None:
        return {"kind": "consistent_with", "relationship": m.group("r"), "upper": None}
    if (m := _BETWEEN.search(text)) is not None:
        return {
            "kind": "between",
            "relationship": m.group("lower"),
            "upper": m.group("upper"),
        }
    if (m := _BELOW.search(text)) is not None:
        return {"kind": "below_table", "relationship": m.group("r"), "upper": None}
    raise AssertionError(f"unrecognised interpretation: {text!r}")


def score_of(total: int, n: int) -> float | None:
    """The fraction the Python is given, from the model's integer total.

    At `n` sites the score is `total / (2n)`. The model compares
    `total * 10000 >= 2 * n * reference` instead, which is the same inequality
    with the division cleared; `Decimal` is used here so the replay does not
    introduce a rounding the model does not have.
    """
    if n == 0:
        return None
    return float(Decimal(total) / (2 * Decimal(n)))


def lower(value: str | None) -> str | None:
    return None if value is None else value.lower()


def claimed(verdict: dict) -> str | None:
    """The row the score was placed at, lowercased, or None.

    `below_table` names the last row only to say the score is under it, so it
    places the pair nowhere; `claimedRelationship` in the Lean model is `none`
    there for the same reason.
    """
    if verdict["kind"] in ("consistent_with", "between"):
        return lower(verdict["relationship"])
    return None


def test_python_matches_model_on_every_interpretation():
    """The real `_interpret_ibs` agrees with the model on all 91 inputs.

    Every field: the kind of answer, the row named, and the row named beside it.
    """
    mismatches = []
    for row in INTERPRET_ROWS:
        total, n = row["total_ibs"], row["n_overlap"]
        got = classify(MODULE._interpret_ibs(score_of(total, n), n))
        want = {
            "kind": row["kind"],
            "relationship": lower(row["relationship"]),
            "upper": lower(row["upper"]),
        }
        got = {k: lower(v) if k != "kind" else v for k, v in got.items()}
        if got != want:
            mismatches.append(f"total={total} n={n}: model {want} != code {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_no_relationship_is_named_below_the_skills_own_minimum():
    """`relationshipNeedsMinimumSites`: 30 of the 91 inputs, all refused."""
    below = [r for r in INTERPRET_ROWS if r["n_overlap"] < MODULE.MIN_SITES_FOR_RELATIONSHIP]
    assert len(below) == 30
    for row in below:
        assert row["kind"] == "insufficient_sites", row
        text = MODULE._interpret_ibs(score_of(row["total_ibs"], row["n_overlap"]), row["n_overlap"])
        assert "No relationship is named" in text, row
        assert "consistent with" not in text and "falls between" not in text, row
        assert "cross-continental" not in text, row


def test_the_minimum_is_not_blanket_caution():
    """`theMinimumStillNamesRelationships`: 61 of the 91 still say something,
    55 of them at a named row. A gate that refused everything would pass the
    rule above and say nothing."""
    named = [r for r in INTERPRET_ROWS if r["kind"] != "insufficient_sites"]
    assert len(named) == 61
    assert len([r for r in named if r["kind"] in ("consistent_with", "between")]) == 55


def test_a_reference_value_is_inclusive_and_one_step_under_is_not():
    """`referenceValueIsInclusive` and `oneTenThousandthUnderMovesTheRow`.

    At the minimum site count a total of `v` shared alleles is a score of exactly
    `v` ten-thousandths, which is why the boundary is checked there.
    """
    n = MODULE.MIN_SITES_FOR_RELATIONSHIP
    for entry in MODULE.IBS_REFERENCE:
        value = int(round(entry["ibs"] * SCALE))
        at = classify(MODULE._interpret_ibs(score_of(value, n), n))
        assert claimed(at) == entry["relationship"].lower(), entry
        under = classify(MODULE._interpret_ibs(score_of(value - 1, n), n))
        assert claimed(under) != entry["relationship"].lower(), entry


def test_only_an_exact_identity_is_consistent_with_the_top_row():
    """`onlyAnExactIdentityIsConsistentWithTheTopRow`."""
    n = MODULE.MIN_SITES_FOR_RELATIONSHIP
    assert classify(MODULE._interpret_ibs(score_of(10000, n), n))["kind"] == "consistent_with"
    for total in (9999, 8500):
        got = classify(MODULE._interpret_ibs(score_of(total, n), n))
        assert got["kind"] == "between", total
        assert got["relationship"].lower() == "parent-child", total


def test_a_whole_run_over_no_overlap_names_nothing_and_does_not_divide_by_zero(tmp_path):
    """The refusal reaches the report, not only `_interpret_ibs`.

    Without this the model's refusal branch could be correct and the skill still
    print a relationship, or raise, on its way there.
    """
    text = MODULE.generate_report(
        input_path=tmp_path / "absent.txt",
        reference_path=tmp_path / "absent-ref.txt",
        ibs_score=None,
        n_overlap=0,
        n_concordant=0,
        per_chrom={},
        user_ancestry={"continental": {}, "n_aims_used": 0, "n_aims_total": 0},
        manuel_ancestry={},
        figures={},
        output_dir=tmp_path,
        is_demo=False,
    )
    assert "No relationship is named" in text
    assert "cross-continental" not in text
    assert "| **IBS Score** | n/a |" in text
