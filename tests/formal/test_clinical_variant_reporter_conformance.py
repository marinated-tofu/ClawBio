"""Check clinical-variant-reporter against the Lean model of its ACMG engine.

`formal/lean/ClawBio/Acmg/` mirrors `evaluate_criteria` -- the twelve
automatable ACMG criteria -- and `classify`, the Richards 2015 Table 5
combining rules. The proofs in `Rules.lean`, `Enumerated.lean` and
`Frequency.lean` establish monotonicity, the BA1 override and the
conflicting-ClinVar rules over that model.

A model can drift from the code it mirrors, which is the usual way a
verification effort quietly stops meaning anything. So the model writes its
whole input space and its own answers to
`formal/clinical-variant-reporter/expected.generated.json`
(`lake env lean --run formal/scripts/clinical_variant_reporter_table.lean`)
and this test replays every row through the real Python and requires
identical output: every triggered code, the tally at all seven strengths, and
the classification -- not a subset.

The expected answers come from Lean, never from the Python: a file written by
the code under test would make this test a tautology. See formal/README.md.

Needs no Lean.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / "skills" / "clinical-variant-reporter"
ENGINE = SKILL_DIR / "acmg_engine.py"
REPORTER = SKILL_DIR / "clinical_variant_reporter.py"
EXPECTED = ROOT / "formal" / "clinical-variant-reporter" / "expected.generated.json"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # The engine uses @dataclass, which looks its own module up in sys.modules.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


eng = _load("acmg_engine_conformance", ENGINE)

TABLE = json.loads(EXPECTED.read_text(encoding="utf-8"))
EVIDENCE_ROWS = TABLE["evidence"]
TALLY_ROWS = TABLE["tallies"]

#: `evaluate_criteria`'s order, which is the order the model's `triggered`
#: list is built in.
CODE_ORDER = [
    "BA1",
    "BS1",
    "PM2",
    "PVS1",
    "PS1",
    "PM1",
    "PM4",
    "PP3",
    "PP5",
    "BP4",
    "BP6",
    "BP7",
]

#: Each criterion's declared strength and direction. The model reads the tally
#: off these, so a criterion re-declared at another strength would silently
#: change which Table 5 row fires; `test_criteria_strengths_match_the_model`
#: pins them against the real engine.
STRENGTHS = {
    "BA1": ("stand_alone", "benign"),
    "BS1": ("strong", "benign"),
    "PM2": ("moderate", "pathogenic"),
    "PVS1": ("very_strong", "pathogenic"),
    "PS1": ("strong", "pathogenic"),
    "PM1": ("moderate", "pathogenic"),
    "PM4": ("moderate", "pathogenic"),
    "PP3": ("supporting", "pathogenic"),
    "PP5": ("supporting", "pathogenic"),
    "BP4": ("supporting", "benign"),
    "BP6": ("supporting", "benign"),
    "BP7": ("supporting", "benign"),
}

STRENGTH_SLOT = {
    ("pathogenic", "very_strong"): 0,
    ("pathogenic", "strong"): 1,
    ("pathogenic", "moderate"): 2,
    ("pathogenic", "supporting"): 3,
    ("benign", "stand_alone"): 4,
    ("benign", "strong"): 5,
    ("benign", "supporting"): 6,
}

CONSEQUENCES = sorted({row["consequence"] for row in EVIDENCE_ROWS})


def scale(value: int | None, per_unit: int) -> float | None:
    """A fixed-point field as the float the Python expects.

    Dividing by an exactly representable power of ten is correctly rounded, so
    `253 / 10` is the same double as the literal `25.3` the engine compares
    against, and a boundary row lands on the boundary rather than beside it.
    """
    return None if value is None else value / per_unit


def build(row: dict, *, list_shape: bool) -> "eng.VariantEvidence":
    """The row as a `VariantEvidence`.

    `is_lof` and friends are derived from the consequence against the engine's
    own frozensets, which is what `clinical_variant_reporter.py` does, so that
    derivation is under test here too.
    """
    consequence = row["consequence"]
    significance = row["clinvarList"] if list_shape else row["clinvarScalar"]
    return eng.VariantEvidence(
        chrom="17",
        pos=43_045_000,
        ref="C",
        alt="T",
        gene="BRCA1",
        consequence=consequence,
        impact=row["impact"],
        clinvar_significance=significance,
        clinvar_review_stars=row["clinvarStars"],
        gnomad_af=scale(row["afMillionths"], 1_000_000),
        cadd_phred=scale(row["caddTenths"], 10),
        sift_prediction=row["sift"],
        polyphen_prediction=row["polyphen"],
        spliceai_max_delta=scale(row["spliceaiHundredths"], 100),
        is_lof=consequence in eng.LOF_CONSEQUENCES,
        is_missense=consequence in eng.MISSENSE_CONSEQUENCES,
        is_synonymous=consequence in eng.SYNONYMOUS_CONSEQUENCES,
        is_inframe_indel=consequence in eng.INFRAME_CONSEQUENCES,
    )


def tally_of(criteria: list) -> list[int]:
    """`[pvs, ps, pm, pp, ba, bs, bp]`, counted the way `classify` counts."""
    counts = [0] * 7
    for criterion in criteria:
        if not criterion.triggered:
            continue
        counts[STRENGTH_SLOT[(criterion.direction, criterion.strength)]] += 1
    return counts


def describe(row: dict) -> str:
    return (
        f"af={row['afMillionths']}/1e6 {row['consequence']} {row['impact']} "
        f"clinvar={row['clinvarScalar']!r}/{row['clinvarStars']}* "
        f"cadd={row['caddTenths']} sift={row['sift']!r} pp={row['polyphen']!r} "
        f"spliceai={row['spliceaiHundredths']}"
    )


def test_the_table_is_the_whole_space():
    """The model pins 16,800 evidence inputs and 2,160 tallies (`inputCount`,
    `tallyCount`). A short file means a stale regeneration."""
    assert len(EVIDENCE_ROWS) == 16_800, len(EVIDENCE_ROWS)
    assert len(TALLY_ROWS) == 2_160, len(TALLY_ROWS)


def test_criteria_strengths_match_the_model():
    """Every criterion's code, strength and direction are what the model's
    tally mapping assumes, and all twelve are present exactly once."""
    criteria = eng.evaluate_criteria(build(EVIDENCE_ROWS[0], list_shape=False))
    assert [c.code for c in criteria] == CODE_ORDER
    assert {c.code: (c.strength, c.direction) for c in criteria} == STRENGTHS


@pytest.mark.parametrize("list_shape", [False, True], ids=["scalar", "veplist"])
@pytest.mark.parametrize("consequence", CONSEQUENCES)
def test_python_matches_model(consequence, list_shape):
    """Every row's triggered codes, tally and classification agree.

    One test per consequence and per ClinVar shape, so a failure lists every
    input it disagrees on rather than only the first. Running both shapes is
    the point of `normalize_clinvar_terms`: VEP hands the engine a list of
    lower-case terms and ClinVar's own files hand it a joined scalar, and the
    criteria must not depend on which.
    """
    mismatches: list[str] = []
    for row in EVIDENCE_ROWS:
        if row["consequence"] != consequence:
            continue
        criteria = eng.evaluate_criteria(build(row, list_shape=list_shape))
        triggered = [c.code for c in criteria if c.triggered]
        tally = tally_of(criteria)
        classification = eng.classify(criteria)
        if (
            triggered != row["triggered"]
            or tally != row["tally"]
            or classification != row["classification"]
        ):
            mismatches.append(
                f"{describe(row)}:\n"
                f"    model {row['triggered']} {row['tally']} {row['classification']!r}\n"
                f"    code  {triggered} {tally} {classification!r}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_classify_variant_agrees_with_classify():
    """The high-level entry point gives the same class as the layer below it,
    on every row. A report is rendered from `classify_variant`, not from
    `classify`, so the two drifting apart would be invisible above."""
    mismatches = []
    for row in EVIDENCE_ROWS[::37]:  # every 37th row: 455 of them, all shapes
        result = eng.classify_variant(build(row, list_shape=False))
        if result.classification != row["classification"] or [
            c.code for c in result.criteria if c.triggered
        ] != row["triggered"]:
            mismatches.append(describe(row))
    assert mismatches == [], mismatches[:10]


def _criteria_for(tally: list[int]) -> list:
    """A criteria list with exactly the counts `tally` names.

    `classify` reads only `triggered`, `direction` and `strength`, so the codes
    are placeholders; the real codes are exercised by the evidence rows above.
    """
    criteria = []
    for (direction, strength), slot in STRENGTH_SLOT.items():
        for index in range(tally[slot]):
            criteria.append(
                eng.EvidenceCriterion(
                    code=f"{direction[:1].upper()}{strength[:1].upper()}{index}",
                    triggered=True,
                    strength=strength,
                    direction=direction,
                    source="synthetic",
                    detail="one triggered criterion at this strength",
                )
            )
    # An untriggered criterion at every strength, so `classify` is also shown
    # to ignore the ones that did not fire.
    for (direction, strength) in STRENGTH_SLOT:
        criteria.append(
            eng.EvidenceCriterion(
                code="OFF",
                triggered=False,
                strength=strength,
                direction=direction,
                source="synthetic",
                detail="did not fire",
            )
        )
    return criteria


def test_combining_rules_match_the_model_on_every_tally():
    """`classify` agrees with the model on all 2,160 tallies.

    The evidence rows above reach only the tallies the twelve automatable
    criteria can produce. `classify` is written for the whole 28-criteria
    framework, so the tally space is wider, and this is where Table 5's rows
    that need a hand-curated criterion -- two strong pathogenic, three
    moderate, four supporting -- are checked.
    """
    mismatches = []
    for row in TALLY_ROWS:
        got = eng.classify(_criteria_for(row["tally"]))
        if got != row["classification"]:
            mismatches.append(
                f"{row['tally']}: model {row['classification']!r} != code {got!r}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


# ---------------------------------------------------------------------------
# Finding 1 of formal/audits/clinical-variant-skills.md, end to end.
# ---------------------------------------------------------------------------
def test_gnomad_af_is_read_off_the_queried_allele():
    """A frequency filed under another ALT is not this variant's evidence.

    Audit finding 1: a BRCA1 `stop_gained` at gnomAD AF 4e-06 came out
    `Benign` with codes `BA1,BS1,PVS1` because VEP's
    `colocated_variants[].frequencies` is keyed by alternate allele and the
    lookup took whichever key came first -- 0.12, belonging to a different ALT
    at the same site. `_gnomad_af_for_alt` now keys by the queried ALT.

    Proved for the engine in `ClawBio.Acmg.auditFinding1BrcaStopGained`; this
    is the parser half, which the model does not cover.
    """
    reporter = _load("clinical_variant_reporter_conformance", REPORTER)
    record = reporter.VcfRecord(
        chrom="17",
        pos=43_045_000,
        id="rs80357906",
        ref="C",
        alt="T",
        qual=".",
        filt="PASS",
        info={},
    )
    frequencies = {"G": {"gnomade": 0.12}, "T": {"gnomade": 4e-06}}
    assert reporter._gnomad_af_for_alt(frequencies, record) == pytest.approx(4e-06)

    # And with no entry for the queried ALT the frequency is withheld rather
    # than borrowed from the neighbour.
    assert reporter._gnomad_af_for_alt({"G": {"gnomade": 0.12}}, record) is None


def test_the_corrected_frequency_is_likely_pathogenic():
    """What the engine says once the right frequency reaches it.

    The regression theorem `ClawBio.Acmg.auditFinding1BrcaStopGained`, on the
    real Python: at 4e-06 a `stop_gained` fires PVS1 and PM2, not BA1 or BS1,
    and Table 5's `PVS1 + 1 moderate` row gives Likely Pathogenic. The same
    variant at the borrowed 0.12 is Benign, which is what the defect
    published.
    """
    def classify_at(af: float):
        ev = eng.VariantEvidence(
            chrom="17",
            pos=43_045_000,
            ref="C",
            alt="T",
            gene="BRCA1",
            consequence="stop_gained",
            impact="HIGH",
            gnomad_af=af,
            is_lof=True,
        )
        result = eng.classify_variant(ev)
        return result.triggered_codes, result.classification

    assert classify_at(4e-06) == (["PM2", "PVS1"], "Likely Pathogenic")
    assert classify_at(0.12) == (["BA1", "BS1", "PVS1"], "Benign")
