"""Check variant-annotation against the Lean model of its priority layer.

`formal/lean/ClawBio/VariantAnn/` mirrors `classify_clinvar_bucket`,
`is_rare_variant`, `is_clinically_relevant`, `review_reasons_for` and
`compute_priority` -- everything downstream of `gnomad_af` and
`clinvar_significance`, which is where the Tier that reaches the clinician is
decided. `Rules.lean` proves that a conflicting ClinVar record never reaches
Tier 1, that Tier 1 is reachable only through `is_clinically_relevant`, that a
globally common variant is never called rare, and that a worse consequence is
never triaged lower.

A model can drift from the code it mirrors. So the model writes its whole
input space and its own answers to
`formal/variant-annotation/expected.generated.json`
(`lake env lean --run formal/scripts/variant_annotation_table.lean`) and this
test replays every row through the real Python and requires identical output:
the bucket, the rarity flag, the clinical-relevance flag, the score, the tier
and the whole ordered list of review reasons -- not a subset.

The expected answers come from Lean, never from the Python: a file written by
the code under test would make this test a tautology. See formal/README.md.

Needs no Lean.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "variant-annotation" / "variant_annotation.py"
EXPECTED = ROOT / "formal" / "variant-annotation" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("variant_annotation_conformance", SKILL)
va = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(va)

ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
BUCKETS = sorted({row["clinvarBucket"] for row in ROWS})


def scale(value: int | None, per_unit: int) -> float | None:
    """A fixed-point field as the float the Python expects.

    Dividing by an exactly representable power of ten is correctly rounded, so
    `1000 / 1_000_000` is the same double as the literal `0.001` the rarity
    test compares against, and a boundary row lands on the boundary.
    """
    return None if value is None else value / per_unit


def annotation_for(row: dict) -> dict:
    """The row as the annotation dict `compute_priority` reads.

    `clinvar_bucket`, `is_rare` and `clinically_relevant` are computed by the
    real functions rather than copied from the row, exactly as
    `normalize_annotation` computes them, so the chain from the significance
    string to the tier is under test and not only its last link.
    """
    significance = row["clinvarSignificance"]
    annotation = {
        "impact_tier": row["impactTier"],
        "clinvar_significance": significance,
        "clinvar_bucket": va.classify_clinvar_bucket(significance),
        "gnomad_af": scale(row["afMillionths"], 1_000_000),
        "population_outlier_flag": row["outlier"],
        "consequence_severity_rank": row["severityRank"],
    }
    annotation["is_rare"] = va.is_rare_variant(annotation["gnomad_af"])
    annotation["clinically_relevant"] = va.is_clinically_relevant(annotation)
    return annotation


def describe(row: dict) -> str:
    return (
        f"{row['impactTier']} clinvar={row['clinvarSignificance']!r} "
        f"af={row['afMillionths']}/1e6 outlier={row['outlier']} "
        f"rank={row['severityRank']}"
    )


def test_the_table_is_the_whole_space():
    """The model pins 4,320 inputs (`inputCount`). A short file means a stale
    regeneration."""
    assert len(ROWS) == 4_320, len(ROWS)


def test_impact_tier_normalisation_matches_the_model():
    """The five impact values the model enumerates are the five
    `impact_tier` can return, and nothing else reaches the score."""
    assert sorted({row["impactTier"] for row in ROWS}) == [
        "HIGH",
        "LOW",
        "MODERATE",
        "MODIFIER",
        "UNKNOWN",
    ]
    assert sorted(va.IMPACT_SCORES) == ["HIGH", "LOW", "MODERATE", "MODIFIER"]
    assert va.impact_tier("not_a_vep_impact") == "UNKNOWN"


@pytest.mark.parametrize("bucket", BUCKETS)
def test_python_matches_model(bucket):
    """Every row's bucket, flags, score, tier and reasons agree.

    One test per ClinVar bucket, so a failure lists every input it disagrees
    on rather than only the first.
    """
    mismatches: list[str] = []
    for row in ROWS:
        if row["clinvarBucket"] != bucket:
            continue
        annotation = annotation_for(row)
        score, tier, reasons = va.compute_priority(annotation)
        got = (
            annotation["clinvar_bucket"],
            annotation["is_rare"],
            annotation["clinically_relevant"],
            score,
            tier,
            reasons,
        )
        want = (
            row["clinvarBucket"],
            row["isRare"],
            row["clinicallyRelevant"],
            row["priorityScore"],
            row["priorityBucket"],
            row["reviewReasons"],
        )
        if got != want:
            mismatches.append(f"{describe(row)}:\n    model {want}\n    code  {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_the_model_covers_every_bucket_the_code_can_return():
    """No branch of `classify_clinvar_bucket`'s ordered match is unmodelled."""
    assert set(BUCKETS) == set(va.CLINVAR_BUCKET_SCORES)


def test_normalize_annotation_agrees_end_to_end():
    """The same answers through the real `normalize_annotation`.

    `compute_priority` is called from `normalize_annotation`, which builds the
    annotation dict out of a VEP entry. A row's significance and frequency are
    put into a VEP-shaped entry here so the assembly is under test as well as
    the decision.
    """
    mismatches = []
    for row in ROWS[::17]:  # every 17th row: 255 of them, all buckets
        af = scale(row["afMillionths"], 1_000_000)
        colocated: dict = {}
        if af is not None:
            colocated["frequencies"] = {"T": {"gnomade": af}}
        colocated["clin_sig"] = (
            [row["clinvarSignificance"]] if row["clinvarSignificance"] else []
        )
        entry = {
            "transcript_consequences": [
                {
                    "consequence_terms": ["missense_variant"],
                    "impact": row["impactTier"],
                    "gene_symbol": "GENE1",
                }
            ],
            "colocated_variants": [colocated],
        }
        record = {
            "input_id": "v1",
            "chrom": "1",
            "pos": 1000,
            "ref": "C",
            "alt": "T",
            "genotype": "0/1",
        }
        got = va.normalize_annotation(record, entry)
        if (
            got["clinvar_bucket"] != row["clinvarBucket"]
            or got["is_rare"] != row["isRare"]
            or got["clinically_relevant"] != row["clinicallyRelevant"]
        ):
            mismatches.append(
                f"{describe(row)}: model "
                f"{row['clinvarBucket']}/{row['isRare']}/{row['clinicallyRelevant']} "
                f"!= code {got['clinvar_bucket']}/{got['is_rare']}/"
                f"{got['clinically_relevant']}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


# ---------------------------------------------------------------------------
# Finding 2 of formal/audits/clinical-variant-skills.md, end to end.
# ---------------------------------------------------------------------------
def test_a_subpopulation_frequency_is_not_the_variants_gnomad_af():
    """APOE rs429358 is not rare because one ancestry group is rare in it.

    Audit finding 2: with global AF 0.15 the skill reported
    `gnomad_af 0.0008`, `is_rare true` and Tier 1, because
    `extract_frequency_fields` took whichever gnomAD-looking label came first
    rather than the whole-dataset one. `GNOMAD_GLOBAL_LABELS` now names the
    four whole-dataset labels and nothing else answers the rarity question.

    The model's rule 4 -- a globally common variant is never called rare --
    is proved for every `Int` frequency in
    `ClawBio.VariantAnn.globallyCommonIsNeverRare`; this is the extraction
    half, which the model does not cover.
    """
    entry = {
        "colocated_variants": [
            {
                "frequencies": {
                    "C": {
                        "gnomade_afr": 0.0008,
                        "gnomade_eas": 0.092,
                        "gnomade": 0.15,
                    }
                }
            }
        ]
    }
    freqs = va.extract_frequency_fields(entry, "C")
    assert freqs["gnomad_af"] == pytest.approx(0.15)
    assert va.is_rare_variant(freqs["gnomad_af"]) is False


def test_a_conflicting_record_is_not_published_as_rare_pathogenic():
    """The regression theorem `ClawBio.VariantAnn.conflictingWithPathogenicTermIsNotTier1`
    on the real Python.

    `is_clinically_relevant` read `has_pathogenic_clinvar` on the raw string
    rather than `classify_clinvar_bucket`'s answer, so this record was
    published with `clinvar_bucket=conflicting` and `priority_bucket=Tier 1`
    on the same row, with the review reason `rare_pathogenic_clinvar` beside
    the reason `conflicting`.
    """
    annotation = annotation_for(
        {
            "impactTier": "HIGH",
            "clinvarSignificance": "Conflicting_interpretations_of_pathogenicity;Pathogenic",
            "afMillionths": 4,
            "outlier": False,
            "severityRank": 3,
        }
    )
    assert annotation["clinvar_bucket"] == "conflicting"
    assert annotation["clinically_relevant"] is False
    _score, tier, reasons = va.compute_priority(annotation)
    assert tier == "Tier 2"
    assert reasons == ["high_impact", "conflicting"]
