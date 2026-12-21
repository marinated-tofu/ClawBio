"""Check pharmgx-reporter against the tla-ts model of its genotype calls.

formal/pharmgx/ holds a TypeScript mirror of call_diplotype and
call_phenotype. tla-ts model-checks that mirror over every alt-allele copy
count for every star-allele and DPYD gene, and formal/scripts/pharmgx-table.ts
writes the mirror's answer for each of those inputs to
formal/pharmgx/expected.generated.json.

This test replays every row against the real Python. It needs no Node, so CI
runs it on every PR; the model checker and the proofs run in their own job.
A mismatch means the model and the implementation have drifted apart, and
whichever is wrong, the pair can no longer be trusted. See formal/README.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "pharmgx-reporter"))

import pharmgx_reporter as pgx  # noqa: E402

EXPECTED = ROOT / "formal" / "pharmgx" / "expected.generated.json"


def load_rows():
    return json.loads(EXPECTED.read_text())


def snps_for(gene: str, copies: list[int]) -> dict:
    """Build the pgx_snps dict for a copy-count vector.

    copies[i] is the number of alt alleles at the gene's i-th variant, or -1
    when the SNP is not on the chip. The genotype string is alt repeated that
    many times, padded with a reference base that is not the alt.
    """
    gdef = pgx.GENE_DEFS[gene]
    snps = {}
    for (rsid, vdef), count in zip(gdef["variants"].items(), copies, strict=True):
        if count < 0:
            continue
        alt = vdef["alt"].upper()
        ref = "A" if alt != "A" else "G"
        snps[rsid] = {"genotype": alt * count + ref * (2 - count)}
    return snps


ROWS = load_rows()


def test_table_covers_every_modeled_gene():
    """Every star-allele and DPYD gene is in the generated table."""
    modeled = {
        name
        for name, gdef in pgx.GENE_DEFS.items()
        if gdef.get("type", "star") in ("star", "dpyd")
    }
    assert {row["gene"] for row in ROWS} == modeled
    # 4 inputs per SNP: not tested, 0, 1 or 2 alt alleles.
    assert len(ROWS) == sum(4 ** len(pgx.GENE_DEFS[g]["variants"]) for g in modeled)


def case_id(row) -> str:
    return f"{row['gene']}-{''.join('x' if c < 0 else str(c) for c in row['calls'])}"


@pytest.mark.parametrize("gene", sorted({row["gene"] for row in ROWS}))
def test_python_matches_model(gene):
    """The real call_diplotype and call_phenotype agree with the model.

    One test per gene, each covering every copy-count vector for that gene,
    so a failure names each input it disagrees on rather than only the first.
    """
    mismatches = []
    for row in ROWS:
        if row["gene"] != gene:
            continue
        diplotype = pgx.call_diplotype(gene, snps_for(gene, row["calls"]))
        phenotype = pgx.call_phenotype(gene, diplotype)
        if (diplotype, phenotype) != (row["diplotype"], row["phenotype"]):
            mismatches.append(
                f"{case_id(row)}: model {row['diplotype']!r}/{row['phenotype']!r} "
                f"!= code {diplotype!r}/{phenotype!r}"
            )
    assert mismatches == [], "\n".join(mismatches[:10])


# --- Properties the model checks, restated against the Python itself -------
# These are the invariants from formal/pharmgx/pharmgx.tla.ts. The model
# checks them over the mirror; these check them over the shipped code, so a
# reader who doesn't run tla-ts still sees what is claimed.


def fully_tested(row) -> bool:
    return -1 not in row["calls"]


def test_every_full_genotype_maps_to_a_phenotype():
    """No fully genotyped result falls through to 'Unknown (unmapped ...)'."""
    unmapped = [
        (row["gene"], row["calls"], row["diplotype"])
        for row in ROWS
        if fully_tested(row) and row["phenotype"].startswith("Unknown")
    ]
    assert unmapped == []


def test_no_function_allele_is_never_normal_metabolizer():
    """A detected no-function allele never reports normal metabolism."""
    offenders = []
    for row in ROWS:
        if not fully_tested(row):
            continue
        variants = list(pgx.GENE_DEFS[row["gene"]]["variants"].values())
        has_no_function = any(
            count > 0 and vdef["effect"] == "no_function"
            for count, vdef in zip(row["calls"], variants, strict=True)
        )
        if has_no_function and row["phenotype"] == "Normal Metabolizer":
            offenders.append((row["gene"], row["calls"], row["diplotype"]))
    assert offenders == []


def test_dpyd_follows_cpic_activity_score():
    """DPYD matches CPIC's activity score with the two lowest-function alleles.

    This is the rule PR #499 established. formal/pharmgx/DpydConservative.tla
    proves, for any number of variant alleles, that taking the two
    lowest-function ones can only over-call severity, never under-call it.
    """
    for row in ROWS:
        if row["gene"] != "DPYD" or not fully_tested(row):
            continue
        variants = list(pgx.GENE_DEFS["DPYD"]["variants"].values())
        # Half units so the scores stay integers: 0 no function, 1 decreased, 2 normal.
        alleles = []
        for count, vdef in zip(row["calls"], variants, strict=True):
            alleles.extend([0 if vdef["effect"] == "no_function" else 1] * count)
        alleles.extend([2, 2])
        alleles.sort()
        score = alleles[0] + alleles[1]
        expected = (
            "Poor Metabolizer"
            if score <= 1
            else "Intermediate Metabolizer"
            if score <= 3
            else "Normal Metabolizer"
        )
        assert row["phenotype"] == expected, (row["calls"], row["diplotype"])


@pytest.mark.xfail(
    reason=(
        "Found by the tla-ts model: with three or more variant alleles detected, "
        "call_diplotype keeps only the first two and drops the rest silently. "
        "Its ranking separates no_function from everything else, so a "
        "normal-function allele such as CYP2D6 *2 takes a slot ahead of a "
        "decreased-function allele such as *10 or *41. CYP2D6 homozygous for "
        "*2, *10 and *41 reports *2/*2, Normal Metabolizer. DPYD is unaffected: "
        "its alleles are all no-function or decreased-function. Needs a "
        "pharmacogenomics decision on the fix, so it is recorded, not patched. "
        "See formal/README.md."
    ),
    strict=True,
)
def test_detected_alleles_are_never_dropped_silently():
    """A reported diplotype accounts for every detected variant allele, or says it can't."""
    offenders = []
    for row in ROWS:
        if not fully_tested(row) or row["phenotype"].startswith("Indeterminate"):
            continue
        variants = list(pgx.GENE_DEFS[row["gene"]]["variants"].values())
        detected = [
            vdef["allele"]
            for count, vdef in zip(row["calls"], variants, strict=True)
            if count > 0 and vdef["effect"] in ("no_function", "decreased_function")
        ]
        reported = set(row["diplotype"].split("/"))
        dropped = [a for a in detected if a not in reported]
        if dropped:
            offenders.append((row["gene"], row["calls"], row["diplotype"], dropped))
    assert offenders == [], offenders[:5]
