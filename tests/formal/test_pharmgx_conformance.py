"""Check pharmgx-reporter against the Lean model of its genotype calls.

formal/lean/ClawBio/Pharmgx/ holds a Lean 4 mirror of call_diplotype and
call_phenotype. Its theorems are proved over every alt-allele copy count for
every star-allele and DPYD gene, and formal/scripts/export_pharmgx.py writes
the mirror's answer for each of those inputs to
formal/pharmgx/expected.generated.json.

This test replays every row against the real Python. It needs no Lean, so CI
runs it on every PR; the proofs run in their own job. A mismatch means the
model and the implementation have drifted apart, and whichever is wrong, the
pair can no longer be trusted. See formal/README.md.

Only the star-allele and DPYD genes are modelled. VKORC1 and SLCO1B1 (gene
type "genotype") and MTHFR (type "mthfr") are outside both the model and this
replay, and so is everything downstream of the phenotype: phenotype_to_key,
get_warfarin_rec, lookup_drugs and the dosage cards.
"""

from __future__ import annotations

import itertools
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
# These are the theorems of formal/lean/ClawBio/Pharmgx/Rules.lean. Lean
# proves them over the mirror; these check them over the shipped code, so a
# reader who does not run Lean still sees what is claimed.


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

    This is the rule PR #499 established. dpydFollowsCpic in
    formal/lean/ClawBio/Pharmgx/Cpic.lean proves that taking the two
    lowest-function alleles can only over-call severity, never under-call it.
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


def test_every_detected_allele_is_named_or_its_absence_disclosed():
    """A diplotype accounts for every detected variant allele.

    Two slots cannot hold three alleles, so some patients carry more than the
    pair names. The rule is that the report says so: either every detected
    variant allele appears in the pair, or the diplotype carries a
    `(+n more variant allele...)` count. This was a finding, recorded as a
    strict xfail: `call_diplotype` kept the first two alleles and dropped the
    rest in silence, and its ranking separated no-function from everything
    else, so CYP2D6 `*2` (normal function) took a slot ahead of `*10` and
    `*41`. A patient homozygous for all three was reported `*2/*2`, Normal
    Metabolizer. `_pair_from_counts` now ranks every copy by function and
    discloses what it could not hold.
    """
    offenders = []
    for row in ROWS:
        if row["phenotype"].startswith("Indeterminate"):
            continue
        variants = list(pgx.GENE_DEFS[row["gene"]]["variants"].values())
        detected = [
            vdef["allele"]
            for count, vdef in zip(row["calls"], variants, strict=True)
            if count > 0
        ]
        named = row["diplotype"].split("(")[0].strip().split("/")
        dropped = [a for a in detected if a not in named]
        if dropped and "more variant allele" not in row["diplotype"]:
            offenders.append((row["gene"], row["calls"], row["diplotype"], dropped))
    assert offenders == [], offenders[:5]


def test_a_confident_call_is_never_overturned_by_an_untested_snp():
    """On partial coverage the report either settles the call or says it can't.

    The second finding: with a variant detected, the star-allele branch
    returned a bare diplotype and the untested SNPs vanished from the report. A
    CYP2C19 patient typed at one SNP of four and homozygous `*17` was reported
    an Ultrarapid Metabolizer, while the untested SNPs could have made them a
    Poor Metabolizer. `call_diplotype` now tries every genotype of the missing
    SNPs and only publishes a phenotype they all agree on.

    Checked here against the real Python over every partially genotyped row in
    the table, so it does not rest on the Lean model.
    """
    offenders = []
    for row in ROWS:
        if fully_tested(row) or row["phenotype"].startswith("Indeterminate"):
            continue
        gene = row["gene"]
        untested = [i for i, c in enumerate(row["calls"]) if c < 0]
        for combo in itertools.product((0, 1, 2), repeat=len(untested)):
            calls = list(row["calls"])
            for i, k in zip(untested, combo, strict=True):
                calls[i] = k
            diplotype = pgx.call_diplotype(gene, snps_for(gene, calls))
            phenotype = pgx.call_phenotype(gene, diplotype)
            if phenotype != row["phenotype"]:
                offenders.append((gene, row["calls"], row["phenotype"], calls, phenotype))
                break
    assert offenders == [], offenders[:5]
