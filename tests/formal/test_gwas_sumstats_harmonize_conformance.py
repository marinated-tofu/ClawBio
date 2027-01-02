"""Check gwas-sumstats-harmonize against the Lean model of its allele alignment.

formal/lean/ClawBio/GwasHarmonize/ holds a Lean mirror of `is_palindromic`,
`classify_alignment`, `resolve_palindromic` and the row-level decision in
`align_reference.align`. Rules.lean proves the rules the mirror keeps, and
formal/gwas-sumstats-harmonize/expected.generated.json carries every input of
the three modelled spaces with the decision expected for it.

The file is written by formal/scripts/export_gwas_sumstats_harmonize.py, which
restates the rules against allele facts read out of the shipped library, and is
checked against the Lean model by `lake env lean --run
../scripts/gwas_sumstats_harmonize_table.lean --check`. This test replays every
row against the real functions, comparing every field of the decision: the
case, the resolution, the outcome, both output alleles, the output EAF, the
output BETA and the EAF-filled flag. It needs no Lean, so CI runs it on every
PR. See formal/README.md.

Frequencies and effect sizes in the table are in thousandths, and are handed to
the Python as the exact decimal each stands for, so the replay introduces no
rounding the model does not have. `null` is an absent value: the column was
empty.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "gwas-sumstats-harmonize"
LIB_PATH = SKILL / "workflow" / "scripts" / "lib" / "harmonize_lib.py"
ALIGN_PATH = SKILL / "workflow" / "scripts" / "align_reference.py"
EXPECTED = ROOT / "formal" / "gwas-sumstats-harmonize" / "expected.generated.json"
SCALE = 1_000


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


LIB = _load(LIB_PATH, "gwas_harmonize_lib_conformance")
ALIGN = _load(ALIGN_PATH, "gwas_align_reference_conformance")

ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
CLASSIFY_ROWS = [r for r in ROWS if r["space"] == "classify"]
RESOLVE_ROWS = [r for r in ROWS if r["space"] == "resolve"]
ALIGN_ROWS = [r for r in ROWS if r["space"] == "align"]


def decimal_text(thousandths: int | None) -> str:
    """The exact decimal a thousandths value stands for, or the empty column."""
    if thousandths is None:
        return ""
    return str(Decimal(thousandths) / Decimal(SCALE))


def as_thousandths(text: str) -> int | None:
    """Back from a written column to thousandths, exactly."""
    if text == "" or text is None:
        return None
    value = Decimal(text) * SCALE
    assert value == value.to_integral_value(), f"{text!r} is not a whole number of thousandths"
    return int(value)


def to_float(thousandths: int | None) -> float | None:
    return None if thousandths is None else float(Decimal(thousandths) / Decimal(SCALE))


def test_the_table_is_the_whole_modelled_space():
    """Sizes match `inputCount`, and no classify row is duplicated."""
    assert len(CLASSIFY_ROWS) == 2401
    assert len(RESOLVE_ROWS) == 1300
    assert len(ALIGN_ROWS) == 160
    keys = {(r["ea"], r["nea"], r["ref"], r["alt"]) for r in CLASSIFY_ROWS}
    assert len(keys) == len(CLASSIFY_ROWS)


def test_the_exported_band_is_the_shipped_one():
    """`Alleles.lean` is generated from the library's own constant."""
    lo, hi = LIB.PALINDROMIC_BAND
    assert (lo * SCALE, hi * SCALE) == (400, 600)
    assert 0 < lo < 0.5 < hi < 1




def test_python_matches_model_on_every_allele_quadruple():
    """`classify_alignment` answers as the model does on all 2,401 quadruples.

    One test over the whole space, so a failure names every quadruple it
    disagrees on rather than only the first.
    """
    mismatches = []
    for row in CLASSIFY_ROWS:
        got = LIB.classify_alignment(row["ea"], row["nea"], row["ref"], row["alt"])
        if got != row["case"]:
            mismatches.append(
                f"EA={row['ea']} NEA={row['nea']} REF={row['ref']} ALT={row['alt']}: "
                f"model {row['case']} != code {got}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_the_palindromic_test_is_reverse_complement_equality():
    """The model defines `isPalindromic a b` as `revComp a == b`; the code must agree."""
    for row in CLASSIFY_ROWS:
        assert LIB.is_palindromic(row["ea"], row["nea"]) is row["palindromic_pair"], row
        if row["palindromic_pair"]:
            assert LIB.complement(row["ea"]) == row["nea"], row


def test_a_palindromic_pair_is_never_resolved_by_complement_alone():
    """`aPalindromicPairIsNeverResolvedByComplementAlone`: 343 of 2,401 quadruples.

    This is the defect. `is_palindromic` tested single bases only, so AG/CT --
    its own reverse complement, exactly like A/T -- was classified from the
    alleles: against REF=AG ALT=CT it came out `swapped`, negating BETA and
    rewriting EAF as 1 - EAF on no frequency evidence.
    """
    palindromic = [r for r in CLASSIFY_ROWS if r["palindromic_pair"]]
    assert len(palindromic) == 343
    assert any(len(r["ea"]) > 1 for r in palindromic), "no multi-base palindrome in the space"
    for row in palindromic:
        assert row["case"] in ("palindromic", "mismatch"), row
        assert LIB.classify_alignment(row["ea"], row["nea"], row["ref"], row["alt"]) in (
            "palindromic", "mismatch"), row


def test_an_mnv_palindrome_is_not_resolved_by_complement():
    """`anMnvPalindromeIsNotResolvedByComplement`, on the exact reproducing input."""
    assert LIB.is_palindromic("AG", "CT") is True
    assert LIB.classify_alignment("AG", "CT", "AG", "CT") == "palindromic"
    assert LIB.classify_alignment("AG", "CT", "CT", "AG") == "palindromic"
    assert LIB.resolve_palindromic("AG", "CT", 0.3, "AG", "CT", 0.3) == "strand_flipped"
    assert LIB.resolve_palindromic("AG", "CT", None, "AG", "CT", 0.3) is None


def test_a_quadruple_is_never_resolved_two_ways_at_once():
    """`aDefiniteCaseIsTheOnlyRelationThatHolds`: 2,058 of 2,401 have distinct alleles."""
    operations = ("aligned", "swapped", "strand_flipped", "strand_flipped_swapped")
    distinct = [r for r in CLASSIFY_ROWS if r["ea"] != r["nea"]]
    assert len(distinct) == 2058
    assert sum(1 for r in distinct if r["case"] in operations) == 144
    for row in distinct:
        ea, nea, ref, alt = row["ea"], row["nea"], row["ref"], row["alt"]
        cea, cnea = LIB.complement(ea), LIB.complement(nea)
        held = [
            (ea, nea) == (alt, ref),
            (ea, nea) == (ref, alt),
            (cea, cnea) == (alt, ref),
            (cea, cnea) == (ref, alt),
        ]
        if row["case"] in operations:
            assert sum(held) == 1, row
        if row["case"] == "mismatch":
            assert sum(held) == 0, row




def test_python_matches_model_on_every_palindromic_resolution():
    """`resolve_palindromic` answers as the model does on all 1,300 inputs."""
    mismatches = []
    for row in RESOLVE_ROWS:
        got = LIB.resolve_palindromic(
            row["ea"], row["nea"], to_float(row["eaf_thousandths"]),
            row["ref"], row["alt"], to_float(row["af_thousandths"]),
        )
        if got != row["case"]:
            mismatches.append(
                f"EA={row['ea']} REF={row['ref']} ALT={row['alt']} "
                f"eaf={row['eaf_thousandths']} af={row['af_thousandths']}: "
                f"model {row['case']} != code {got}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_a_missing_frequency_never_resolves_a_palindrome():
    """`aMissingFrequencyCannotResolve`: 247 of the 1,300 inputs, none resolved."""
    absent = [r for r in RESOLVE_ROWS
              if r["eaf_thousandths"] is None or r["af_thousandths"] is None]
    assert len(absent) == 247
    for row in absent:
        assert row["case"] is None, row


def test_a_frequency_inside_the_band_never_resolves_a_palindrome():
    """`aFrequencyInsideTheBandCannotResolve`: 845 of the 1,300 inputs."""
    lo, hi = (int(f * SCALE) for f in LIB.PALINDROMIC_BAND)
    inside = [r for r in RESOLVE_ROWS
              if r["eaf_thousandths"] is not None and r["af_thousandths"] is not None
              and (lo <= r["eaf_thousandths"] <= hi or lo <= r["af_thousandths"] <= hi)]
    assert len(inside) == 845
    for row in inside:
        assert row["case"] is None, row
    assert sum(1 for r in RESOLVE_ROWS if r["case"] is not None) == 208


def test_the_band_is_closed_at_both_edges_in_the_real_code():
    """`theBandIsClosedAtBothEdges` and `theShippedBandEdgesAreUnresolvable`.

    A frequency exactly on an edge is inside the band and resolves nothing; one
    thousandth outside it resolves the site.
    """
    assert LIB.resolve_palindromic("A", "T", 0.400, "A", "T", 0.8) is None
    assert LIB.resolve_palindromic("A", "T", 0.600, "A", "T", 0.8) is None
    assert LIB.resolve_palindromic("A", "T", 0.8, "A", "T", 0.400) is None
    assert LIB.resolve_palindromic("A", "T", 0.399, "A", "T", 0.8) == "swapped"
    assert LIB.resolve_palindromic("A", "T", 0.601, "A", "T", 0.8) == "strand_flipped"


def test_the_sign_turns_over_exactly_when_the_frequencies_disagree():
    """`theSignTurnsOverExactlyWhenTheFrequenciesDisagree`: 104 of 1,300 negate."""
    negating = 0
    for row in RESOLVE_ROWS:
        if row["case"] is None:
            continue
        assert row["case"] in ("aligned", "swapped", "strand_flipped", "strand_flipped_swapped")
        same_side = (row["eaf_thousandths"] > 500) == (row["af_thousandths"] > 500)
        assert row["case"].endswith("swapped") is not same_side, row
        negating += row["case"].endswith("swapped")
    assert negating == 104



DROP_REASON = {"mismatch": "allele_mismatch",
               "palindromic_unresolved": "palindromic_unresolved",
               "not_in_reference": "not_in_reference"}


def replay_align(row_spec: dict, candidates: list[dict], drop_unmatched: bool) -> dict:
    """One row through the real `align`, in the shape the model answers.

    With no reference row at the position `align` is not reached: that branch
    lives in `align_reference.main` and is replayed here, and exercised end to
    end by `test_the_not_in_reference_branch_reaches_the_user`.
    """
    row = {
        "SNP": "rs1", "CHR": "1", "BP": "1000",
        "EA": row_spec["ea"], "NEA": row_spec["nea"],
        "EAF": decimal_text(row_spec["eaf_thousandths"]),
        "BETA": decimal_text(row_spec["beta_thousandths"]),
        "SE": "0.05", "P": "1e-8", "N": "10000",
    }
    counts: Counter = Counter()
    if not candidates:
        counts["not_in_reference"] += 1
        outcome = "dropped_not_in_reference" if drop_unmatched else "kept_unaligned"
        return {"outcome": outcome, "op": None, "out_ea": row["EA"], "out_nea": row["NEA"],
                "out_eaf_thousandths": row_spec["eaf_thousandths"],
                "out_beta_thousandths": row_spec["beta_thousandths"], "eaf_filled": False}
    tuples = [(c["ref"], c["alt"], decimal_text(c["af_thousandths"])) for c in candidates]
    aligned = ALIGN.align(row, tuples, counts)
    if aligned is None:
        reason = "palindromic_unresolved" if counts["palindromic_unresolved"] else "mismatch"
        assert counts[reason] == 1, counts
        return {"outcome": f"dropped_{reason}", "op": None,
                "out_ea": row_spec["ea"], "out_nea": row_spec["nea"],
                "out_eaf_thousandths": row_spec["eaf_thousandths"],
                "out_beta_thousandths": row_spec["beta_thousandths"], "eaf_filled": False}
    ops = [k for k in counts if k != "eaf_filled"]
    assert len(ops) == 1, counts
    return {"outcome": "aligned", "op": ops[0],
            "out_ea": aligned["EA"], "out_nea": aligned["NEA"],
            "out_eaf_thousandths": as_thousandths(aligned["EAF"]),
            "out_beta_thousandths": as_thousandths(aligned["BETA"]),
            "eaf_filled": bool(counts["eaf_filled"])}


FIELDS = ("outcome", "op", "out_ea", "out_nea", "out_eaf_thousandths",
          "out_beta_thousandths", "eaf_filled")


def test_python_matches_model_on_every_alignment_input():
    """Every field of the row-level decision, over all 160 enumerated inputs.

    Every field, not a subset: the outcome, the operation applied, both output
    alleles, the output frequency, the output effect size and the EAF-filled
    flag.
    """
    mismatches = []
    for row in ALIGN_ROWS:
        got = replay_align(row["row"], row["candidates"], row["drop_unmatched"])
        key = (f"{row['row']['ea']}/{row['row']['nea']} eaf={row['row']['eaf_thousandths']} "
               f"vs {[(c['ref'], c['alt'], c['af_thousandths']) for c in row['candidates']]} "
               f"drop={row['drop_unmatched']}")
        for field in FIELDS:
            if got[field] != row[field]:
                mismatches.append(f"{key}: {field} model {row[field]} != code {got[field]}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_every_outcome_is_reached():
    """`alignmentOutcomesAreAllReached`: no rule below is about an unreachable case."""
    counts = Counter(r["outcome"] for r in ALIGN_ROWS)
    assert counts == {"aligned": 28, "dropped_mismatch": 94,
                      "dropped_palindromic_unresolved": 18,
                      "dropped_not_in_reference": 10, "kept_unaligned": 10}


def test_a_row_that_cannot_be_resolved_is_dropped_with_a_reason():
    """`everyDroppedRowNamesAReason` and `anUnresolvedPalindromeIsDroppedAsOne`.

    No row is passed through unaligned except one with no reference position at
    all, which `--keep-unmatched` asks for explicitly.
    """
    for row in ALIGN_ROWS:
        if row["outcome"] == "aligned":
            continue
        if row["outcome"] == "kept_unaligned":
            assert row["candidates"] == [] and not row["drop_unmatched"], row
            continue
        reason = row["outcome"].removeprefix("dropped_")
        assert reason in DROP_REASON, row
    unresolved = [r for r in ALIGN_ROWS if r["outcome"] == "dropped_palindromic_unresolved"]
    assert len(unresolved) == 18
    for row in unresolved:
        assert any(
            LIB.classify_alignment(row["row"]["ea"], row["row"]["nea"], c["ref"], c["alt"])
            == "palindromic"
            and LIB.resolve_palindromic(row["row"]["ea"], row["row"]["nea"],
                                        to_float(row["row"]["eaf_thousandths"]),
                                        c["ref"], c["alt"], to_float(c["af_thousandths"])) is None
            for c in row["candidates"]
        ), row


def test_every_aligned_row_has_ea_equal_to_the_reference_alt():
    """`everyAlignedRowHasEaEqualToTheReferenceAlt`: the column header's claim."""
    aligned = [r for r in ALIGN_ROWS if r["outcome"] == "aligned"]
    assert len(aligned) == 28
    for row in aligned:
        got = replay_align(row["row"], row["candidates"], row["drop_unmatched"])
        matched = [c for c in row["candidates"] if c["alt"] == got["out_ea"]]
        assert matched, row
        assert got["out_nea"] == matched[0]["ref"], row


def test_the_eaf_is_filled_only_after_alignment():
    """`theEafIsFilledOnlyAfterAlignment`: 6 of the 160 inputs fill it.

    The frequency that lands in the file is then the frequency of the row's own
    effect allele, not of whichever allele the reference called ALT.
    """
    filled = [r for r in ALIGN_ROWS if r["eaf_filled"]]
    assert len(filled) == 6
    for row in filled:
        assert row["row"]["eaf_thousandths"] is None, row
        matched = [c for c in row["candidates"] if c["alt"] == row["out_ea"]]
        assert matched and row["out_eaf_thousandths"] == matched[0]["af_thousandths"], row


def test_only_a_swap_negates_the_effect():
    """`onlyASwapNegatesTheEffect`: 6 of the 160 inputs come out negated."""
    negated = 0
    for row in ALIGN_ROWS:
        if row["outcome"] == "aligned":
            assert (row["out_beta_thousandths"] == -row["row"]["beta_thousandths"]) is \
                row["op"].endswith("swapped"), row
        else:
            assert row["out_beta_thousandths"] == row["row"]["beta_thousandths"], row
        negated += row["out_beta_thousandths"] < 0
    assert negated == 6


def test_the_not_in_reference_branch_reaches_the_user(tmp_path):
    """The model's not-in-reference outcomes are what the real stage script does.

    `align` never sees these rows; `align_reference.main` counts them and either
    drops them or keeps them unaligned. Both are run here end to end, because a
    branch replayed only in this test would be a branch nothing checks.
    """
    ref = tmp_path / "ref.tsv"
    ref.write_text("CHR\tBP\tREF\tALT\tAF\n1\t2000\tA\tG\t0.3\n", encoding="utf-8")
    src = tmp_path / "in.tsv"
    src.write_text(
        "SNP\tCHR\tBP\tEA\tNEA\tEAF\tBETA\tSE\tP\tN\n"
        "rs1\t1\t1000\tG\tA\t0.3\t0.25\t0.05\t1e-8\t10000\n",
        encoding="utf-8",
    )
    for drop, kept_rows in (("true", 0), ("false", 1)):
        out = tmp_path / f"out_{drop}.tsv"
        summary = tmp_path / f"s_{drop}.json"
        result = subprocess.run(
            [sys.executable, str(ALIGN_PATH), "--input", str(src), "--reference", str(ref),
             "--out", str(out), "--summary-json", str(summary), "--drop-unmatched", drop],
            capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr
        data = json.loads(summary.read_text())
        assert data["alignment"] == {"not_in_reference": 1}
        assert data["rows_out"] == kept_rows
        body = [l for l in out.read_text().splitlines()[1:] if l.strip()]
        assert len(body) == kept_rows
        if kept_rows:
            assert body[0].split("\t")[3:5] == ["G", "A"]
