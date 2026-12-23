"""
extract_genotypes.py — SNP lookup with forward-strand normalisation
For each SNP in the panel, extracts the genotype from the parsed data dict.

A call is scored only when every one of its bases belongs to a single strand
reading of the site: both bases drawn from {ref, risk}, or both from their
complements. A genotype that mixes the two readings, or that carries a base the
site does not have, is an allele_mismatch with no risk count — it is a data
error, not evidence. Resolving it by looking for the risk allele on either
strand in turn read a risk allele off a base the site cannot carry: at
rs1801133 (MTHFR, ref C, risk T) the call `AC` was normalised to `TG` and
scored one copy of 677T.

Palindromic A/T and C/G SNPs are never flipped: strand cannot be inferred from
the genotype alone, so their alleles are taken as reported on the plus strand,
which is correct for 23andMe and AncestryDNA exports.

The panel covers single-nucleotide sites only, so a call that is not exactly
two bases (a VCF multi-allelic join, an indel, a truncated field) is a failed
call for that SNP. It used to reach snp_raw_score, which raises ValueError on
anything but 0, 1 or 2 copies, aborting the whole report.
"""

COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}

# SNPs where both alleles are complementary (ambiguous strand)
AMBIGUOUS_PAIRS = {frozenset(["A", "T"]), frozenset(["C", "G"])}


def flip_genotype(genotype: str) -> str:
    """Return the complement strand genotype."""
    return "".join(COMPLEMENT.get(b, b) for b in genotype)


def is_ambiguous(ref: str, alt: str) -> bool:
    return frozenset([ref, alt]) in AMBIGUOUS_PAIRS


def strand_readings(ref_allele: str, risk_allele: str) -> tuple[set, set]:
    """The bases the site can carry on the plus strand and on the minus strand."""
    plus = {a for a in (ref_allele, risk_allele) if a}
    return plus, {COMPLEMENT.get(a, a) for a in plus}


def extract_snp_genotypes(genotype_table: dict, snp_panel: list) -> dict:
    """
    For each SNP in the panel, look up the genotype in genotype_table.

    Returns dict keyed by rsid:
    {
      "rsid": "rs1801133",
      "status": "found" | "not_tested",
      "genotype": "CT",           # raw as reported
      "normalised": "CT",         # forward-strand normalised
      "risk_allele": "T",
      "risk_count": 1             # 0, 1, or 2 copies of risk allele
    }
    """
    results = {}

    for snp in snp_panel:
        rsid = snp["rsid"]
        risk_allele = snp["risk_allele"]
        ref_allele = snp.get("ref_allele", "")

        if rsid not in genotype_table:
            results[rsid] = {
                "rsid": rsid,
                "gene": snp["gene"],
                "status": "not_tested",
                "genotype": None,
                "normalised": None,
                "risk_allele": risk_allele,
                "risk_count": None,
                "nutrient_domain": snp["nutrient_domain"],
            }
            continue

        raw_geno = genotype_table[rsid]
        if not raw_geno or len(raw_geno) != 2:
            # The panel is single-nucleotide throughout, so a call that is not
            # two bases cannot be read at this site. Reported as a failed call
            # rather than scored: three copies of the risk allele used to reach
            # snp_raw_score and raise ValueError, aborting the run.
            if raw_geno:
                print(
                    f"[WARNING] {rsid} ({snp['gene']}): genotype '{raw_geno}' is not a "
                    f"two-base call at a single-nucleotide site. Setting no_call."
                )
            results[rsid] = {
                "rsid": rsid,
                "gene": snp["gene"],
                "status": "no_call",
                "genotype": raw_geno,
                "normalised": None,
                "risk_allele": risk_allele,
                "risk_count": None,
                "nutrient_domain": snp["nutrient_domain"],
                **(
                    {"warning": f"Genotype '{raw_geno}' is not a two-base call"}
                    if raw_geno
                    else {}
                ),
            }
            continue

        # Resolve strand by reading the whole genotype on one strand or the
        # other, never base by base. A palindromic (A/T or C/G) SNP has the
        # same two bases on both strands, so the plus reading is the only one
        # available: flipping it always "succeeds" and turns homozygous
        # reference into homozygous risk, which at rs9939609 (FTO, ref T, risk
        # A) scored a TT call as two copies.
        plus, minus = strand_readings(ref_allele, risk_allele)
        geno_alleles = set(raw_geno)

        if geno_alleles <= plus:
            norm = raw_geno
        elif geno_alleles <= minus and not is_ambiguous(ref_allele, risk_allele):
            norm = flip_genotype(raw_geno)
        else:
            # The genotype carries a base this site does not have on either
            # strand, or mixes the two readings (`AC` at a C/T site). Either is
            # a data error, and neither is evidence about the risk allele.
            print(
                f"[WARNING] {rsid} ({snp['gene']}): genotype '{raw_geno}' is not a "
                f"plus- or minus-strand call for alleles "
                f"'{ref_allele or '?'}/{risk_allele}'. Setting allele_mismatch."
            )
            results[rsid] = {
                "rsid": rsid,
                "gene": snp["gene"],
                "status": "allele_mismatch",
                "genotype": raw_geno,
                "normalised": raw_geno,
                "risk_allele": risk_allele,
                "risk_count": None,
                "nutrient_domain": snp["nutrient_domain"],
                "warning": (
                    f"Genotype '{raw_geno}' is not a plus- or minus-strand call for "
                    f"alleles '{ref_allele or '?'}/{risk_allele}'"
                ),
            }
            continue

        results[rsid] = {
            "rsid": rsid,
            "gene": snp["gene"],
            "status": "found",
            "genotype": raw_geno,
            "normalised": norm,
            "risk_allele": risk_allele,
            "risk_count": norm.count(risk_allele),
            "nutrient_domain": snp["nutrient_domain"],
        }

    return results
