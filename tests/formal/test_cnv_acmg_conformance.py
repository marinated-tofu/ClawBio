"""Check cnv-acmg-classifier against the Lean model of its combining rules.

formal/lean/ClawBio/Cnv/ holds a Lean 4 mirror of how Sections 1 to 5 of the
ClinGen/ACMG CNV metric add up and how the total becomes a classification.
Its theorems cover the monotonicity rules AGENTS.md asks for over every pair
of inputs in that space, and Monotone.lean proves the combining rules for
every total rather than only the reachable ones.

This test replays each of the model's inputs through the real score_cnv, with
a CNV, gene model and dosage map built to drive score_cnv down the branch that
input names. A mismatch means the model and the implementation have drifted.
See formal/README.md.

Two things this replay does not pin. It compares total_score and
classification, not the ACMG evidence codes a curator reads. And the model
collapses _partial_gene_call to two abstract outcomes, so the six sub-calls
it derives from strand and CDS geometry are covered only by the skill's own
tests.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "cnv-acmg-classifier" / "cnv_acmg_classifier.py"
EXPECTED = ROOT / "formal" / "cnv-acmg" / "expected.generated.json"

_spec = importlib.util.spec_from_file_location("cnv_acmg_classifier_formal", SKILL)
cnv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cnv)

ROWS = json.loads(EXPECTED.read_text())

# The CNV under test, and room either side of it for the fixtures.
CHROM, START, END = "1", 1_000_000, 2_000_000


def gene_model(n: int) -> list[dict]:
    """n protein-coding genes inside the CNV, plus one well outside it."""
    width = (END - START) // (n + 2) if n else 1
    rows = [
        {"chrom": CHROM, "start": START + (i + 1) * width, "end": START + (i + 1) * width + 10, "gene": f"GENE{i}"}
        for i in range(n)
    ]
    rows.append({"chrom": CHROM, "start": END + 1_000_000, "end": END + 1_000_100, "gene": "FAR"})
    return rows


def dosage_map(section2: str, cnv_type: str) -> list[dict]:
    """A dosage map that sends score_cnv down the branch `section2` names."""
    score_key = "hi_score" if cnv_type == "loss" else "ts_score"

    def entry(**kw) -> dict:
        row = {
            "chrom": CHROM,
            "name": "ELEM",
            "hi_score": 0,
            "ts_score": 0,
            "benign": False,
            "element_type": "gene",
            "strand": "+",
            "cds_start": None,
            "cds_end": None,
        }
        row.update(kw)
        return row

    if section2 == "none":
        return []
    if section2 == "benign_container":
        # Wholly contains the CNV, so 2F fires.
        return [entry(start=START - 100_000, end=END + 100_000, benign=True, name="BENIGN_REGION")]
    if section2 == "complete":
        # Established and wholly inside the CNV, so 2A fires.
        return [entry(start=START + 100, end=START + 200, **{score_key: 3}, name="ESTABLISHED")]
    if section2 == "partial_lof":
        # Established gene whose 5' end the CNV deletes, coding sequence
        # involved: _partial_gene_call returns 2C-1, +0.90. Needs a loss.
        return [
            entry(
                start=END - 100_000,
                end=END + 500_000,
                **{score_key: 3},
                name="PARTIAL_GENE",
                strand="+",
                cds_start=END - 100_000,
                cds_end=END + 500_000,
            )
        ]
    if section2 == "partial_uncertain":
        # A region-level partial overlap is never scored positively: 2B, 0.00.
        return [
            entry(start=END - 100_000, end=END + 500_000, **{score_key: 3}, name="PARTIAL_REGION", element_type="region")
        ]
    raise AssertionError(section2)


def realizable(row) -> bool:
    """Whether a fixture can drive score_cnv down this row's branch.

    One input in the model's space has no fixture: partial_lof on a gain.
    _partial_gene_call is only reached for a loss, so a partial gain is always
    2B. The model keeps the combination because the scoring layer itself does
    not rule it out.
    """
    return not (row["section2"] == "partial_lof" and row["cnvType"] == "gain")


def build(row) -> dict:
    cnv_type = row["cnvType"]
    return {
        "cnv_id": "TEST",
        "chrom": CHROM,
        "start": START,
        "end": END,
        "type": "DEL" if cnv_type == "loss" else "DUP",
        "case_evidence_points": row["casePoints"] / 100,
        "inheritance": row["inheritance"],
    }


CASES = [row for row in ROWS if realizable(row)]


def test_the_table_is_mostly_realizable():
    """Most of the model's space has a fixture; the rest is documented above."""
    assert len(CASES) > len(ROWS) * 0.8, (len(CASES), len(ROWS))


@pytest.mark.parametrize("section2", ["none", "benign_container", "complete", "partial_lof", "partial_uncertain"])
def test_python_matches_model(section2):
    """score_cnv and classify_score agree with the model on every input.

    One test per Section 2 branch, each covering every gene count, case
    evidence value, inheritance and CNV type, so a failure lists each input it
    disagrees on rather than only the first.
    """
    mismatches = []
    for row in CASES:
        if row["section2"] != section2:
            continue
        result = cnv.score_cnv(build(row), dosage_map(row["section2"], row["cnvType"]), gene_model(row["genes"]))
        got_score = round(result["total_score"] * 100)
        got_class = result["classification"]
        if (got_score, got_class) != (row["score"], row["classification"]):
            mismatches.append(
                f"{row['cnvType']}/{row['section2']}/genes={row['genes']}/case={row['casePoints']}"
                f"/{row['inheritance']}: model {row['score']}/{row['classification']!r} "
                f"!= code {got_score}/{got_class!r}"
                f"  codes={[e['code'] for e in result['evidence']]}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


def test_clingen_worked_example():
    """2A inherited from an unaffected parent is 0.70, a VUS.

    ClinGen's own worked example, cited in the comment in score_cnv:
    1.00 + (-0.30) = 0.70. The source is the ACMG/ClinGen CNV interpretation
    standard (Riggs et al. 2020, PMID 31690835), Section 5B.
    """
    row = {"cnvType": "loss", "section2": "complete", "genes": 0, "casePoints": 0, "inheritance": "inherited_unaffected"}
    result = cnv.score_cnv(build(row), dosage_map("complete", "loss"), gene_model(0))
    assert result["total_score"] == pytest.approx(0.70)
    assert result["classification"] == "Variant of uncertain significance"


def test_benign_region_is_never_pathogenic():
    """A CNV inside an established benign region stays a VUS at worst.

    benignRegionCeiling in formal/lean/ClawBio/Cnv/Monotone.lean proves the
    ceiling for every total, not only the reachable ones: 2F is -1.00, it
    suppresses Section 3, and the most that can follow is 0.90 of case
    evidence plus 0.45 de novo, which is 0.35.
    """
    for case_points in (0, 0.9, 2.0):
        for inheritance in ("unknown", "de_novo"):
            row = {
                "cnvType": "loss",
                "section2": "benign_container",
                "genes": 50,
                "casePoints": case_points * 100,
                "inheritance": inheritance,
            }
            result = cnv.score_cnv(build(row), dosage_map("benign_container", "loss"), gene_model(50))
            assert result["classification"] not in ("Pathogenic", "Likely pathogenic"), result
