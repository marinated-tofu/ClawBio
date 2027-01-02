"""Check clinical-variant-prioritizer against the Lean model of its decisions.

formal/lean/ClawBio/VariantPrioritizer/ holds a Lean mirror of `call_zygosity`,
`classify` and the ranking `screen` prints.
`ClawBio/VariantPrioritizer/Rules.lean` proves the rules over all three of the
mirror's input spaces with `decide`, and `ClawBio/VariantPrioritizer/Table.lean`
writes the mirror's answer for every one of those inputs to
formal/clinical-variant-prioritizer/expected.generated.json.

This test replays every row against the real Python. It needs no Lean, so CI
runs it on every PR; the proofs run in their own job. See formal/README.md.

Three input spaces:

* `zygosity` — every ordered allele pair against every two-base genotype and the
  no-call, 272 rows.
* `classify` — every annotation combination `classify` can distinguish against
  every zygosity, 480 rows.
* `screen` — 2,592 findings lists, for the printed order and the counts.

## Why these tests live here and not in the skill's own suite

`skills/clinical-variant-prioritizer/data/clinical_panel.json` is gitignored and
absent from the checkout, so `api.run()` raises `FileNotFoundError` and
`conftest.py` lists `skills/clinical-variant-prioritizer/tests` in
`BROKEN_TEST_DIRS`: the skill's own suite is not collected, and a regression test
placed there would never run. Nothing below needs the panel. `call_zygosity`
takes a genotype and two alleles; `classify` takes one entry's annotations; and
`screen` takes a panel list, which each row builds for itself. No fixture stands
in for the shipped panel, and nothing here claims anything about which loci the
skill screens — only about what it does with one once it has it. The end-to-end
run through `api.run` stays untestable until the panel is restored.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "clinical-variant-prioritizer"))

from prioritize import (  # noqa: E402
    CATEGORY_RANK,
    build_headline,
    call_zygosity,
    classify,
    screen,
)

EXPECTED = (
    ROOT / "formal" / "clinical-variant-prioritizer" / "expected.generated.json"
)

TABLE = json.loads(EXPECTED.read_text())
ZYGOSITY_ROWS = TABLE["zygosity"]
CLASSIFY_ROWS = TABLE["classify"]
SCREEN_ROWS = TABLE["screen"]


def significance(row: dict) -> str:
    """A ClinVar significance string realising the row's four substring flags.

    `classify` reads the label only through `"pathogenic" in sig`,
    `"benign" in sig`, `"uncertain" in sig` and `"conflicting" in sig`, so the
    category depends on which of the four words the lowercased string contains
    and on nothing else. Each flag combination is realised by concatenating
    exactly the words it sets; the realistic ones are real ClinVar wording —
    `Pathogenic`, `Benign`, `Uncertain significance`, and
    `Conflicting interpretations of pathogenicity`, which sets `conflicting` and
    `pathogenic` together — and the rest are combinations no submitter has
    written that the code would nonetheless accept.
    """
    words = []
    if row["pathogenic"]:
        words.append("pathogenic")
    if row["benign"]:
        words.append("benign")
    if row["uncertain"]:
        words.append("uncertain")
    if row["conflicting"]:
        words.append("conflicting")
    return " ".join(words)


def test_table_sizes_match_the_model():
    """The three spaces are the sizes the Lean `…InputCount` theorems pin."""
    assert len(ZYGOSITY_ROWS) == 272
    assert len(CLASSIFY_ROWS) == 480
    assert len(SCREEN_ROWS) == 2592
    # Every flag combination of the four substring tests, and every category.
    assert len({
        (r["pathogenic"], r["benign"], r["uncertain"], r["conflicting"])
        for r in CLASSIFY_ROWS
    }) == 16
    assert {r["category"] for r in CLASSIFY_ROWS} <= set(CATEGORY_RANK)


def test_category_rank_matches_the_model():
    """`CATEGORY_RANK` is the order the model's `rank` exports."""
    for row in CLASSIFY_ROWS:
        assert CATEGORY_RANK[row["category"]] == row["priority"], row


@pytest.mark.parametrize("ref", ["A", "C", "G", "T"])
def test_python_zygosity_matches_model(ref):
    """The real `call_zygosity` agrees with the model.

    One test per reference allele, each covering every alternate allele and
    every genotype the model allows.
    """
    mismatches = []
    for row in ZYGOSITY_ROWS:
        if row["ref"] != ref:
            continue
        got = call_zygosity(row["genotype"], row["ref"], row["alt"])
        if got != row["zygosity"]:
            mismatches.append(
                f"{row['ref']}/{row['alt']} {row['genotype']!r}: "
                f"model {row['zygosity']} != code {got}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


@pytest.mark.parametrize(
    "inheritance", sorted({r["inheritance"] for r in CLASSIFY_ROWS})
)
def test_python_classify_matches_model(inheritance):
    """The real `classify` agrees with the model, category and priority.

    One test per inheritance model, each covering every significance flag
    combination, severity and zygosity.
    """
    mismatches = []
    for row in CLASSIFY_ROWS:
        if row["inheritance"] != inheritance:
            continue
        entry = {
            "clinvar_significance": significance(row),
            "inheritance": row["inheritance"],
            "condition_severity": row["condition_severity"],
        }
        category, rationale = classify(entry, row["zygosity"])
        got = (category, CATEGORY_RANK[category], bool(rationale))
        want = (row["category"], row["priority"], True)
        if got != want:
            mismatches.append(f"{entry} {row['zygosity']}: model {want} != code {got}")
    assert mismatches == [], "\n".join(mismatches[:10])


def test_classify_always_gives_a_rationale():
    """No category is published without a reason beside it."""
    for row in CLASSIFY_ROWS:
        entry = {
            "clinvar_significance": significance(row),
            "inheritance": row["inheritance"],
            "condition_severity": row["condition_severity"],
        }
        _, rationale = classify(entry, row["zygosity"])
        assert rationale and rationale.strip() == rationale, row


#: One panel entry per category, with the genotype that reaches it. The
#: annotations are the ones `classify` reads; `ref_allele`/`alt_allele` and the
#: genotype are what `call_zygosity` reads.
_RECIPES: dict[str, dict] = {
    "affected": {
        "clinvar_significance": "Pathogenic",
        "inheritance": "ar",
        "genotype": "TT",
    },
    "actionable": {
        "clinvar_significance": "Pathogenic",
        "inheritance": "ad",
        "genotype": "CT",
    },
    "carrier": {
        "clinvar_significance": "Pathogenic",
        "inheritance": "ar",
        "genotype": "CT",
    },
    "uncertain": {
        "clinvar_significance": "Uncertain significance",
        "inheritance": "ad",
        "genotype": "CT",
    },
    "benign": {
        "clinvar_significance": "Benign",
        "inheritance": "ad",
        "genotype": "CT",
    },
    "reference": {
        "clinvar_significance": "Pathogenic",
        "inheritance": "ad",
        "genotype": "CC",
    },
}


def build_panel(findings: list[list]) -> tuple[list[dict], dict[str, str]]:
    """A panel and a genotype dict that screen into exactly these findings.

    `findings` is the model's `[[category, gene], ...]`: each entry becomes one
    panel row whose annotations reach that category, with `gene` rendered as the
    gene name the sort breaks ties on. Gene names are `G0`..`G9`, which sort in
    the same order as the integers the model uses.
    """
    panel = []
    genotypes = {}
    for position, (category, gene) in enumerate(findings):
        recipe = _RECIPES[category]
        variant_id = f"v{position}"
        panel.append(
            {
                "id": variant_id,
                "rsid": None,
                "gene": f"G{gene}",
                "ref_allele": "C",
                "alt_allele": "T",
                "clinvar_significance": recipe["clinvar_significance"],
                "inheritance": recipe["inheritance"],
                "condition_severity": "other",
                "panels": ["ACMG-SF"],
            }
        )
        genotypes[variant_id] = recipe["genotype"]
    return panel, genotypes


def test_the_recipes_reach_the_categories_they_claim():
    """The screen rows mean nothing if the recipes land elsewhere."""
    for category in CATEGORY_RANK:
        panel, genotypes = build_panel([[category, 0]])
        findings, _ = screen(genotypes, panel)
        assert len(findings) == 1, category
        assert findings[0]["category"] == category, (category, findings[0])


@pytest.mark.parametrize("width", [3, 4])
def test_python_screen_matches_model(width):
    """The real `screen` prints the findings in the model's order, with the
    model's counts, and `build_headline` agrees about what is flagged.

    Split by list length so a failure names the lists it disagrees on.
    """
    mismatches = []
    for row in SCREEN_ROWS:
        if len(row["input"]) != width:
            continue
        panel, genotypes = build_panel(row["input"])
        findings, summary = screen(genotypes, panel)
        got = {
            "order": [[f["category"], int(f["gene"][1:])] for f in findings],
            "loci_tested": summary["loci_tested"],
            "loci_carried": summary["loci_carried"],
            "counts": {
                "affected": summary["affected"],
                "actionable": summary["actionable"],
                "carrier": summary["carriers"],
                "uncertain": summary["uncertain"],
                "benign": summary["benign"],
                "reference": summary["reference"],
            },
            "actionable_present": "Actionable finding present" in build_headline(summary),
        }
        want = {
            "order": row["order"],
            "loci_tested": row["loci_tested"],
            "loci_carried": row["loci_carried"],
            "counts": row["counts"],
            "actionable_present": row["actionable_present"],
        }
        if got != want:
            differing = {k: (want[k], got[k]) for k in want if want[k] != got[k]}
            mismatches.append(f"{row['input']}: model/code {differing}")
    assert mismatches == [], "\n".join(mismatches[:5])


def test_a_non_diploid_call_is_refused_not_truncated():
    """The defect this model found, against the real Python.

    `call_zygosity` tested `len(g) < 2`, so a field of three or more bases was
    cut down to its first two: `"CCT"` at a C/T locus came back `ref`, dropping
    the `T` allele in silence, and `"CTT"` came back `het`. A VCF `1/1/1` join, a
    mosaic or triploid call, or a malformed column all arrive that way.
    """
    assert call_zygosity("CCT", "C", "T") is None
    assert call_zygosity("CTT", "C", "T") is None
    assert call_zygosity("TTT", "T", "C") is None
    # …and the guard against over-correcting: two-base calls still resolve, on
    # either strand.
    assert call_zygosity("CC", "C", "T") == "ref"
    assert call_zygosity("CT", "C", "T") == "het"
    assert call_zygosity("TT", "C", "T") == "hom"
    assert call_zygosity("GA", "C", "T") == "het"
    assert call_zygosity("AC", "C", "T") is None


def test_an_unresolvable_call_is_counted_not_tested():
    """A locus the genotype cannot resolve is dropped, not scored."""
    panel, genotypes = build_panel([["actionable", 0]])
    genotypes[panel[0]["id"]] = "CCT"
    findings, summary = screen(genotypes, panel)
    assert findings == []
    assert summary["loci_tested"] == 0
    assert summary["not_tested"] == 1
    assert summary["actionable"] == 0
