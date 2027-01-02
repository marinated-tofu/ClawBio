"""Check igv-validator against the Lean model of its read-level verdict.

formal/lean/ClawBio/Igv/ holds a Lean mirror of `flag_variant`: the eight flag
rules, the `no_coverage` answer, and the status those produce. Rules.lean proves
the rules the mirror keeps, and formal/igv-validator/expected.generated.json
carries every input of the two modelled spaces with the verdict expected for it.

The file is written by formal/scripts/export_igv_validator.py, which restates
the rules against thresholds read out of the shipped module, and is checked
against the Lean model by `lake env lean --run
../scripts/igv_validator_table.lean --check`. This test replays every row
against the real `flag_variant`, comparing the whole flag list in order and the
status. It needs no Lean and no BAM, so CI runs it on every PR. See
formal/README.md.

Percentages in the table are in tenths of a percentage point, which is what
`_pct` rounds its figures to, and are handed to the Python as the decimal each
stands for. `null` is an absent normal (a tumor-only run) or an absent caller
report, which are different from a depth of zero.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "igv-validator" / "igv_validator.py"
EXPECTED = ROOT / "formal" / "igv-validator" / "expected.generated.json"
PCT_SCALE = 10


def load_module():
    spec = importlib.util.spec_from_file_location("igv_validator_conformance", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    # `Variant` is a dataclass, and dataclasses look their module up in
    # sys.modules while the class body runs.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MODULE = load_module()
ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
VERDICT_ROWS = [r for r in ROWS if r["space"] == "verdict"]
CALLER_ROWS = [r for r in ROWS if r["space"] == "caller"]
RANK = {"supported": 2, "flagged": 1, "insufficient": 0, "no_coverage": 0}


def variant(is_sv: bool):
    """A simple SNV, or a symbolic deletion, which is what `is_sv` turns on."""
    if is_sv:
        return MODULE.Variant(id="v", chrom="demo1", pos=100, ref="N", alt="<DEL>", kind="del")
    return MODULE.Variant(id="v", chrom="demo1", pos=100, ref="C", alt="T", kind="snv")


def tumor_counts(spec: dict, other_tenths=None) -> dict:
    """A count dict in the shape `count_variant` returns."""
    return {
        "depth": spec["depth"], "alt": spec["alt"],
        "alt_fwd": spec["alt_fwd"], "alt_rev": spec["alt_rev"],
        "alt_near_read_end": spec["alt_near_read_end"],
        "alt_mean_mapq": 60,
        "other_allele_pct": None if other_tenths is None else other_tenths / PCT_SCALE,
        "split": None, "discordant": None,
    }


def normal_counts(spec: dict | None) -> dict | None:
    if spec is None:
        return None
    return {
        "depth": spec["depth"], "alt": spec["alt"],
        "alt_fwd": spec["alt"], "alt_rev": 0, "alt_near_read_end": 0, "alt_mean_mapq": 60,
        "other_allele_pct": spec["other_allele_tenths"] / PCT_SCALE,
        "split": None, "discordant": None,
    }


def caller_dict(spec: dict | None) -> dict | None:
    if spec is None:
        return None
    return {"alt": spec["alt"], "depth": spec["depth"],
            "vaf_pct": spec["vaf_tenths"] / PCT_SCALE, "sample": "TUMOR"}


def replay(row: dict) -> tuple[list[str], str]:
    flags, status = MODULE.flag_variant(
        variant(row["is_sv"]),
        tumor_counts(row["tumor"]),
        normal_counts(row["normal"]),
        caller_dict(row["caller"]),
    )
    return list(flags), status


def test_the_table_is_the_whole_modelled_space():
    """Sizes match `inputCount`."""
    assert len(VERDICT_ROWS) == 6552
    assert len(CALLER_ROWS) == 420
    assert len(VERDICT_ROWS) == 3 * 2184


def test_the_exported_thresholds_are_the_shipped_ones():
    """`Thresholds.lean` is generated from the module's own constants."""
    assert MODULE.MIN_SUPPORT == 3
    assert MODULE.MIN_VAF * PCT_SCALE == 50
    assert MODULE.LOW_DEPTH == 10
    assert MODULE.STRAND_MIN == 4
    assert MODULE.GERMLINE_OTHER * PCT_SCALE == 200
    assert MODULE.CALLER_VAF_DIFF * PCT_SCALE == 100
    assert 0 < MODULE.MIN_SUPPORT <= MODULE.STRAND_MIN < MODULE.LOW_DEPTH




def test_python_matches_model_on_every_verdict_input():
    """The real `flag_variant` answers as the model does on all 6,552 inputs.

    Every field of the decision, not a subset: the whole flag list in the order
    the rules fire, and the status. One test over the whole space, so a failure
    names every input it disagrees on rather than only the first.
    """
    mismatches = []
    for row in VERDICT_ROWS:
        flags, status = replay(row)
        if flags != row["flags"] or status != row["status"]:
            mismatches.append(
                f"sv={row['is_sv']} t={row['tumor']} n={row['normal']}: "
                f"model {row['flags']}/{row['status']} != code {flags}/{status}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_python_matches_model_on_every_caller_input():
    """The same over the 420 caller inputs, where `caller_disagrees` is in play."""
    mismatches = []
    for row in CALLER_ROWS:
        flags, status = replay(row)
        if flags != row["flags"] or status != row["status"]:
            mismatches.append(
                f"t={row['tumor']} caller={row['caller']}: "
                f"model {row['flags']}/{row['status']} != code {flags}/{status}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_every_verdict_and_every_flag_is_reached():
    """`everyVerdictIsReached` and `everyFlagIsRaisedSomewhere`.

    No rule below is about a verdict or a flag that nothing in the space
    produces.
    """
    statuses = Counter(r["status"] for r in ROWS)
    assert set(statuses) == {"supported", "flagged", "insufficient", "no_coverage"}
    raised = Counter(f for r in ROWS for f in r["flags"])
    assert set(raised) == {
        "normal_support", "low_support", "low_vaf", "strand_bias", "read_end",
        "low_depth", "germline_site", "caller_disagrees", "no_coverage",
    }


def test_the_flags_are_the_fixed_rule_order_filtered():
    """`everyFlagListedFires` and `everyFiringRuleIsListed`, on the list's order.

    A flag list out of order would read as a priority the code does not have.
    """
    order = ["normal_support", "low_support", "low_vaf", "strand_bias", "read_end",
             "low_depth", "germline_site", "caller_disagrees"]
    for row in ROWS:
        if row["flags"] == ["no_coverage"]:
            continue
        assert "no_coverage" not in row["flags"], row
        positions = [order.index(f) for f in row["flags"]]
        assert positions == sorted(positions), row


def test_supported_means_no_flag_and_flagged_names_one():
    """`supportedMeansNoFlagRaised` and `aFlaggedVerdictNamesAFlag`."""
    for row in ROWS:
        if row["status"] == "supported":
            assert row["flags"] == [], row
        if row["status"] == "flagged":
            assert row["flags"], row




def test_no_coverage_is_exactly_no_tumor_reads():
    """`noCoverageIsExactlyNoTumorReads`: 156 of the 2,184 base inputs."""
    for row in ROWS:
        assert (row["status"] == "no_coverage") is (row["tumor"]["depth"] == 0), row
        assert (row["flags"] == ["no_coverage"]) is (row["tumor"]["depth"] == 0), row
    assert sum(1 for r in VERDICT_ROWS if r["tumor"]["depth"] == 0) == 156


def test_no_coverage_is_never_the_same_answer_as_contradicting_coverage():
    """`noCoverageIsNeverTheAnswerForReads`: the defect, on the reproducing input.

    `flag_variant` returned `no_coverage` only when the tumor and the normal
    were both empty, so a position with no tumor reads but a covered normal came
    out `insufficient` -- the same verdict as 50 tumor reads that all show the
    reference allele, and rendered "weak" by `CONCORDANCE` either way. Somatic
    support can only come from the tumor.
    """
    probe = variant(False)
    covered_normal = {"depth": 50, "alt": 0, "other_allele_tenths": 0}
    empty = tumor_counts({"depth": 0, "alt": 0, "alt_fwd": 0, "alt_rev": 0,
                          "alt_near_read_end": 0})
    contradicted = tumor_counts({"depth": 50, "alt": 0, "alt_fwd": 0, "alt_rev": 0,
                                 "alt_near_read_end": 0})
    no_reads = MODULE.flag_variant(probe, empty, normal_counts(covered_normal))
    no_reads_tumor_only = MODULE.flag_variant(probe, empty, None)
    with_reads = MODULE.flag_variant(probe, contradicted, normal_counts(covered_normal))
    assert no_reads == (["no_coverage"], "no_coverage")
    assert no_reads_tumor_only == (["no_coverage"], "no_coverage")
    assert with_reads[1] == "insufficient"
    assert no_reads[1] != with_reads[1]


def test_coverage_with_no_supporting_reads_is_insufficient():
    """`contradictedCoverageIsInsufficient`: reads were seen and they say no."""
    rows = [r for r in ROWS if r["tumor"]["depth"] > 0 and r["tumor"]["alt"] == 0]
    assert rows
    for row in rows:
        assert row["status"] == "insufficient", row




def probe_counts(depth: int, alt: int, fwd: int, near: int) -> dict:
    return tumor_counts({"depth": depth, "alt": alt, "alt_fwd": fwd,
                         "alt_rev": alt - fwd, "alt_near_read_end": near})


@pytest.mark.parametrize(
    "depth, alt, fwd, near, flag, fires",
    [
        (60, 3, 1, 0, "low_support", False),
        (60, 2, 1, 0, "low_support", True),
        (60, 3, 1, 0, "low_vaf", False),
        (61, 3, 1, 0, "low_vaf", True),
        (10, 3, 1, 0, "low_depth", False),
        (9, 3, 1, 0, "low_depth", True),
        (20, 3, 3, 0, "strand_bias", False),
        (20, 4, 4, 0, "strand_bias", True),
        (20, 4, 2, 0, "strand_bias", False),
        (20, 4, 2, 2, "read_end", False),
        (20, 4, 2, 3, "read_end", True),
    ],
)
def test_every_threshold_is_on_the_documented_side_of_its_boundary(
    depth, alt, fwd, near, flag, fires
):
    """`theSupportThresholdIsStrict` and the four theorems beside it."""
    flags, _ = MODULE.flag_variant(variant(False), probe_counts(depth, alt, fwd, near), None)
    assert (flag in flags) is fires, (depth, alt, fwd, near, flags)


def test_the_germline_test_is_inclusive():
    """`theGermlineTestIsInclusive`: `>=`, so exactly 20.0% is a germline site."""
    for tenths, expected in ((200, True), (199, False)):
        flags, _ = MODULE.flag_variant(
            variant(False), probe_counts(60, 3, 1, 0),
            normal_counts({"depth": 60, "alt": 0, "other_allele_tenths": tenths}),
        )
        assert ("germline_site" in flags) is expected, tenths


def test_the_caller_threshold_is_strict():
    """`theCallerThresholdIsStrict`: 10.0 points apart is not a disagreement.

    At a depth of 1,000 one tenth of a VAF point is one read, so the boundary is
    reachable exactly.
    """
    caller = {"alt": 0, "depth": 20, "vaf_pct": 0.0, "sample": "T"}
    assert MODULE.caller_disagrees(probe_counts(1000, 100, 50, 0), caller) is False
    assert MODULE.caller_disagrees(probe_counts(1000, 101, 50, 0), caller) is True
    assert MODULE.caller_disagrees(probe_counts(1000, 100, 50, 0), None) is False
    assert MODULE.caller_disagrees(probe_counts(1000, 100, 50, 0),
                                   {"alt": 0, "depth": 0, "vaf_pct": None}) is False


def test_a_depth_below_the_minimum_is_never_supported():
    """`aDepthBelowTheMinimumIsNeverSupported`, however favourable the ratio.

    468 of the 2,184 base inputs have a tumor depth below the minimum and above
    zero; the loop below adds the fully-supported pileups at each such depth,
    which are the cases a ratio-only rule would call supported.
    """
    below = [r for r in ROWS if 0 < r["tumor"]["depth"] < MODULE.LOW_DEPTH]
    assert below
    for row in below:
        assert row["status"] != "supported", row
        assert "low_depth" in row["flags"], row
    for depth in range(1, MODULE.LOW_DEPTH):
        flags, status = MODULE.flag_variant(
            variant(False), probe_counts(depth, depth, depth // 2, 0), None)
        assert status != "supported", (depth, flags)
        assert "low_depth" in flags




def with_extra_support(t: dict) -> dict:
    """One more supporting read carrying no artifact signal, as the model adds it."""
    fwd = t["alt_fwd"] + 1 if 2 * t["alt_fwd"] <= t["alt"] else t["alt_fwd"]
    return {"depth": t["depth"] + 1, "alt": t["alt"] + 1, "alt_fwd": fwd,
            "alt_rev": t["alt"] + 1 - fwd, "alt_near_read_end": t["alt_near_read_end"]}


def with_extra_contradiction(t: dict) -> dict:
    return {**t, "depth": t["depth"] + 1}


def base_rows() -> list[dict]:
    """The first third of the verdict space: the inputs the comparisons start from."""
    return VERDICT_ROWS[:2184]


def test_more_supporting_reads_never_move_the_verdict_toward_flagged():
    """`moreCleanSupportNeverMovesTheVerdictTowardFlagged`: 2,184 comparisons.

    204 of them raise the verdict, so the rule is not holding because nothing
    ever changes.
    """
    raised = 0
    for row in base_rows():
        before = replay(row)[1]
        after = MODULE.flag_variant(
            variant(row["is_sv"]), tumor_counts(with_extra_support(row["tumor"])),
            normal_counts(row["normal"]), caller_dict(row["caller"]),
        )[1]
        assert RANK[after] >= RANK[before], (row, before, after)
        raised += RANK[after] > RANK[before]
    assert raised == 204


def test_more_contradicting_reads_never_move_the_verdict_toward_supported():
    """`moreContradictingReadsNeverMoveTheVerdictTowardSupported`.

    Stated where the depth already meets the minimum: 1,560 of the 2,184, on 20
    of which the verdict falls. The 20 inputs where a contradicting read *helps*
    are all at `LOW_DEPTH - 1`, where the extra read carries the depth over the
    floor -- which is what the floor is for, and is
    `theOnlyWayAContradictingReadHelpsIsCrossingTheDepthFloor`.
    """
    deep = fell = helped = 0
    for row in base_rows():
        before = replay(row)[1]
        after = MODULE.flag_variant(
            variant(row["is_sv"]), tumor_counts(with_extra_contradiction(row["tumor"])),
            normal_counts(row["normal"]), caller_dict(row["caller"]),
        )[1]
        if row["tumor"]["depth"] >= MODULE.LOW_DEPTH:
            deep += 1
            assert RANK[after] <= RANK[before], (row, before, after)
            fell += RANK[after] < RANK[before]
        if RANK[after] > RANK[before]:
            helped += 1
            assert row["tumor"]["depth"] + 1 == MODULE.LOW_DEPTH, row
    assert (deep, fell, helped) == (1560, 20, 20)


def test_the_one_place_support_hurts_is_the_strand_gate():
    """`theOnlyWaySupportHurtsIsTheStrandGate`: 8 of the 2,184 base inputs.

    A fourth supporting read on the strand the first three were already on turns
    `supported` into `flagged`, because the single-strand check only applies
    from `STRAND_MIN` reads. That is the documented intent -- three reads on one
    strand cannot show a bias -- and it is the only place in the space where
    support makes the verdict worse.
    """
    hurt = []
    for row in base_rows():
        before = replay(row)[1]
        t = row["tumor"]
        biased = {"depth": t["depth"] + 1, "alt": t["alt"] + 1, "alt_fwd": t["alt_fwd"] + 1,
                  "alt_rev": t["alt"] - t["alt_fwd"],
                  "alt_near_read_end": t["alt_near_read_end"]}
        after = MODULE.flag_variant(
            variant(row["is_sv"]), tumor_counts(biased),
            normal_counts(row["normal"]), caller_dict(row["caller"]),
        )[1]
        if RANK[after] < RANK[before]:
            hurt.append((row, before, after))
    assert len(hurt) == 8
    for row, before, after in hurt:
        assert (before, after) == ("supported", "flagged"), row
        assert row["tumor"]["alt"] + 1 == MODULE.STRAND_MIN, row
        assert row["tumor"]["alt_fwd"] == row["tumor"]["alt"], row
        assert not row["is_sv"], row


def test_a_caller_disagreement_only_ever_adds_a_flag():
    """`callerDisagreementOnlyEverAddsAFlag`: 192 of the 420 caller inputs disagree."""
    disagreed = 0
    for row in CALLER_ROWS:
        flags, status = replay(row)
        without = MODULE.flag_variant(
            variant(False), tumor_counts(row["tumor"]), None, None)
        assert RANK[status] <= RANK[without[1]], row
        if without[1] in ("insufficient", "no_coverage"):
            assert status == without[1], row
        if "caller_disagrees" in flags:
            disagreed += 1
            assert set(flags) - {"caller_disagrees"} == set(without[0]), row
    assert disagreed == 192
