"""Check rare-high-impact-variants against the Lean model of its banding.

formal/lean/ClawBio/RareHighImpact/ holds a Lean mirror of `_carries_alt`,
`_zygosity`, `_is_high_impact`, the banding and counting inside `run_analysis`
and the refusal it raises when no record in the input carries a consequence
annotation. Rules.lean proves the rules the mirror keeps, and
formal/rare-high-impact-variants/expected.generated.json carries every input of
the two modelled spaces with the decision expected for it.

The file is written by formal/scripts/export_rare_high_impact_variants.py,
which restates the banding against cutoffs read out of the shipped module, and
is checked against the Lean model by `lake env lean --run
../scripts/rare_high_impact_table.lean --check`. This test replays every row
against the real `run_analysis`, comparing every field of the summary. It needs
no Lean, so CI runs it on every PR. See formal/README.md.

An allele frequency in the table is in millionths, and is handed to the Python
as the exact decimal it stands for, so that the replay introduces no rounding
the model does not have. `null` is an absent frequency: no AF key carried a
number.
"""

from __future__ import annotations

import importlib.util
import json
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = (
    ROOT / "skills" / "rare-high-impact-variants" / "rare_high_impact_variants.py"
)
EXPECTED = ROOT / "formal" / "rare-high-impact-variants" / "expected.generated.json"
SCALE = 1_000_000

#: result.json key for each count field of the model's `Summary`.
FIELDS = {
    "processed": "variants_processed",
    "carried": "carried_variants",
    "annotated_carried": "consequence_annotated_carried",
    "high_impact_carried": "high_impact_carried",
    "headline": "rare_high_impact_count",
    "frequency_unknown": "high_impact_frequency_unknown",
    "common": "high_impact_common",
}


def load_module():
    spec = importlib.util.spec_from_file_location("rare_high_impact_variants", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
BAND_ROWS = [r for r in ROWS if r["space"] == "band"]
SUMMARY_ROWS = [r for r in ROWS if r["space"] == "summary"]


def af_text(millionths: int | None) -> str | None:
    """The frequency as a decimal string, so `float()` sees what the model means.

    10,000 millionths becomes `"0.01"`, whose `float` is the same object as the
    module's own `DEFAULT_MAX_AF` literal, so a boundary row tests the boundary
    rather than a floating-point neighbour of it.
    """
    if millionths is None:
        return None
    return str(Decimal(millionths) / Decimal(SCALE))


def variant_dict(spec: dict) -> dict:
    """One record in the shape `validate_input` produces.

    The frequency goes through the real `_pop_af`, so the AF-key handling and
    the non-finite refusal are on the path rather than bypassed.
    """
    info = {}
    text = af_text(spec["af_millionths"])
    if text is not None:
        info["AF_TGP"] = text
    return {
        "chrom": "1", "pos": "1000", "ref": "C", "alt": "T",
        "gt": spec["gt"],
        "consequence": spec["consequence"],
        "gene": "GENE",
        "clnsig": "",
        "pop_af": MODULE._pop_af(info, "1:1000 C>T"),
        "rsid": "",
    }


def analyse(specs: list[dict]):
    """`run_analysis` on a list of records, or None when it refuses."""
    data = {"variants": [variant_dict(s) for s in specs], "source": "table"}
    try:
        return MODULE.run_analysis(data)
    except ValueError:
        return None


def test_the_table_is_the_whole_modelled_space():
    """Sizes match `inputCount`, and no band row is duplicated."""
    assert len(BAND_ROWS) == 400  # 8 genotypes x 5 annotations x 10 frequencies
    assert len(SUMMARY_ROWS) == 450  # empty + 400 singletons + 49 probe pairs
    keys = {
        (r["variant"]["gt"], r["variant"]["consequence"], r["variant"]["af_millionths"])
        for r in BAND_ROWS
    }
    assert len(keys) == len(BAND_ROWS)


def test_the_exported_cutoffs_are_the_shipped_ones():
    """`Terms.lean` is generated from the module's own constants."""
    assert MODULE.DEFAULT_MAX_AF * SCALE == pytest.approx(10_000)
    assert MODULE.ULTRA_RARE_AF * SCALE == pytest.approx(1_000)
    assert 0 < MODULE.ULTRA_RARE_AF < MODULE.DEFAULT_MAX_AF


# --------------------------------------------------------------------------- #
# 1. Banding one record
# --------------------------------------------------------------------------- #


def band_from_summary(result: dict) -> str:
    """Which band the one record under test landed in.

    The sentinel in front of it is annotated and not carried, so it contributes
    to `variants_processed` and to the annotation gate and to nothing else; every
    other count in the result belongs to the record under test.
    """
    if result["carried_variants"] == 0:
        return "not_carried"
    if result["high_impact_carried"] == 0:
        return "carried_not_high_impact"
    if result["by_rarity"]["ultra_rare"] == 1:
        return "ultra_rare"
    if result["by_rarity"]["rare"] == 1:
        return "rare"
    if result["high_impact_frequency_unknown"] == 1:
        return "frequency_unknown"
    if result["high_impact_common"] == 1:
        return "common"
    raise AssertionError(f"no band accounts for {result}")


def test_python_matches_model_on_every_record():
    """The real `run_analysis` bands all 400 records as the model does.

    One test over the whole space, so a failure names every record it disagrees
    on rather than only the first.
    """
    mismatches = []
    for row in BAND_ROWS:
        result = analyse([row["sentinel"], row["variant"]])
        assert result is not None, row  # the sentinel is annotated, so never refused
        got = band_from_summary(result)
        if got != row["band"]:
            mismatches.append(
                f"{row['variant']['gt']} {row['variant']['consequence']!r} "
                f"af={row['variant']['af_millionths']}: model {row['band']} != code {got}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_zygosity_matches_the_model_on_every_record():
    """`zygosityOf`, which the findings table prints beside each variant."""
    for row in BAND_ROWS:
        assert MODULE._zygosity(row["variant"]["gt"]) == row["zygosity"], row


def test_absence_of_a_frequency_is_never_evidence_of_rarity():
    """`absenceOfAFrequencyIsNotRarity`: 40 of the 400 records, none counted."""
    absent = [r for r in BAND_ROWS if r["variant"]["af_millionths"] is None]
    assert len(absent) == 40
    for row in absent:
        assert row["band"] not in ("ultra_rare", "rare"), row
        result = analyse([row["sentinel"], row["variant"]])
        assert result["rare_high_impact_count"] == 0, row


def test_every_band_is_reached():
    """`everyBandIsReached`: no rule below is about a bucket nothing lands in."""
    counts = {}
    for row in BAND_ROWS:
        counts[row["band"]] = counts.get(row["band"], 0) + 1
    assert counts == {
        "not_carried": 100,
        "carried_not_high_impact": 180,
        "ultra_rare": 24,
        "rare": 36,
        "frequency_unknown": 12,
        "common": 48,
    }


def test_both_cutoffs_are_strict_in_the_real_code():
    """`cutoffsAreStrict` and `defaultCutoffsAreStrict`, at the boundaries.

    At the rarity threshold a variant is common; one millionth under it is rare.
    At the ultra-rare cutoff it is rare; one millionth under it is ultra-rare.
    """
    high_impact = "SO:0001587|nonsense"
    sentinel = {"gt": "0/0", "consequence": "SO:0001583|missense_variant", "af_millionths": None}
    for millionths, want in ((10_000, "common"), (9_999, "rare"),
                             (1_000, "rare"), (999, "ultra_rare")):
        variant = {"gt": "0/1", "consequence": high_impact, "af_millionths": millionths}
        result = analyse([sentinel, variant])
        assert band_from_summary(result) == want, (millionths, want)


def test_a_low_impact_splice_term_is_never_counted():
    """`notHighImpactIsNeverCounted`, on the substring trap.

    `splice_donor_region_variant` contains `splice_donor` and is LOW impact in
    Ensembl's predicted-consequence table, so it must not be credited.
    """
    rows = [r for r in BAND_ROWS
            if r["variant"]["consequence"] == "splice_donor_region_variant"
            and r["variant"]["gt"] == "0/1"]
    assert len(rows) == 10
    for row in rows:
        assert row["band"] == "carried_not_high_impact", row
        assert band_from_summary(analyse([row["sentinel"], row["variant"]])) == \
            "carried_not_high_impact", row


# --------------------------------------------------------------------------- #
# 2. The figures, and the refusal
# --------------------------------------------------------------------------- #


def test_python_matches_model_on_every_input_file():
    """Every count field of `run_analysis`, over all 450 enumerated inputs.

    Every field of the decision, not a subset: the nine counts the model carries
    and the refusal itself.
    """
    mismatches = []
    for row in SUMMARY_ROWS:
        result = analyse(row["variants"])
        key = ",".join(
            f"{v['gt']}/{v['consequence']}/{v['af_millionths']}" for v in row["variants"]
        ) or "<empty>"
        if row["outcome"] == "refused":
            if result is not None:
                mismatches.append(f"{key}: model refused, code reported {result}")
            continue
        if result is None:
            mismatches.append(f"{key}: model reported, code refused")
            continue
        for field, result_key in FIELDS.items():
            if result[result_key] != row[field]:
                mismatches.append(
                    f"{key}: {field} model {row[field]} != code {result[result_key]}"
                )
        for field in ("ultra_rare", "rare"):
            if result["by_rarity"][field] != row[field]:
                mismatches.append(
                    f"{key}: by_rarity.{field} model {row[field]} "
                    f"!= code {result['by_rarity'][field]}"
                )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_an_input_with_no_consequence_annotation_is_refused():
    """`unannotatedInputIsRefused`: 81 of the 450 inputs, every one refused.

    This is finding 4 of formal/audits/clinical-variant-skills.md: the real
    Corpas chr20 VCF, 105,006 records and not one annotated, came out as "0 rare
    high-impact variants carried" with exit 0.
    """
    refused = [r for r in SUMMARY_ROWS if r["outcome"] == "refused"]
    assert len(refused) == 81
    for row in refused:
        assert row["variants"], row
        assert all(not MODULE._consequence_terms(v["consequence"]) for v in row["variants"]), row
        assert analyse(row["variants"]) is None, row


def test_an_empty_input_is_reported_as_nothing_rather_than_refused():
    """`anEmptyInputIsReportedAsNothing`: the guard is `if variants and not ...`."""
    result = analyse([])
    assert result is not None
    assert result["variants_processed"] == 0
    assert result["rare_high_impact_count"] == 0


def test_the_refusal_is_not_blanket_caution():
    """`mostInputsAreStillReported`: 369 of the 450 inputs are reported."""
    assert len([r for r in SUMMARY_ROWS if r["outcome"] == "reported"]) == 369


def test_the_headline_never_exceeds_the_records_that_carried_an_annotation():
    """`headlineNeverExceedsAnnotatedCarried`, restated against the shipped code.

    84 of the inputs have a non-zero headline and 213 have a headline strictly
    below the annotated-carried count, so the rule is neither trivially tight
    nor trivially zero.
    """
    non_zero = strictly_below = 0
    for row in SUMMARY_ROWS:
        if row["outcome"] == "refused":
            continue
        result = analyse(row["variants"])
        assert result["rare_high_impact_count"] <= result["consequence_annotated_carried"], row
        assert result["consequence_annotated_carried"] <= result["carried_variants"], row
        assert result["carried_variants"] <= result["variants_processed"], row
        non_zero += result["rare_high_impact_count"] > 0
        strictly_below += (
            result["rare_high_impact_count"] < result["consequence_annotated_carried"]
        )
    assert (non_zero, strictly_below) == (84, 213)


def test_the_high_impact_carried_records_are_all_accounted_for():
    """`highImpactCarriedIsAccountedFor` and `headlineIsTheRarityBands`.

    Nothing falls out of the breakdown: a loss-of-function record nobody
    accounted for is what would let "0 rare" stand beside one.
    """
    for row in SUMMARY_ROWS:
        if row["outcome"] == "refused":
            continue
        result = analyse(row["variants"])
        r = result["by_rarity"]
        assert result["rare_high_impact_count"] == r["ultra_rare"] + r["rare"], row
        assert result["high_impact_carried"] == (
            r["ultra_rare"] + r["rare"]
            + result["high_impact_frequency_unknown"]
            + result["high_impact_common"]
        ), row


def test_the_refusal_reaches_the_user_through_a_real_vcf(tmp_path):
    """The model's refusal is a file the skill refuses, not an unreachable state.

    `validate_input` and `run_analysis` must agree about what is refusable, since
    `run_analysis` is importable on its own.
    """
    path = tmp_path / "unannotated.vcf"
    path.write_text(
        "##fileformat=VCFv4.2\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE\n"
        "1\t100\t.\tC\tT\t.\tPASS\tAF_TGP=0.0002\tGT\t0/1\n",
        encoding="utf-8",
    )
    data = MODULE.validate_input(path)
    assert len(data["variants"]) == 1
    with pytest.raises(ValueError, match="carries a molecular consequence"):
        MODULE.run_analysis(data)
