#!/usr/bin/env python3
"""
ClawBio Genome Comparator
=========================
Compare your genome to George Church (PGP-1) and estimate ancestry composition.

Usage:
    python genome_compare.py --input your_23andme.txt --output results/
    python genome_compare.py --demo --output results/

The reference genome is George Church's public 23andMe data from the
Personal Genome Project (hu43860C, CC0 licensed).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

# --- Shared ClawBio library ------------------------------------------------ #
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.parsers import (
    detect_format,
    parse_genetic_file,
    genotypes_to_simple,
    genotypes_to_positions,
    open_genetic_file,
    stage_from_icloud,
)
from clawbio.common.checksums import sha256_hex
from clawbio.common.report import write_result_json
from clawbio.common.reproducibility import (
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #

SKILL_DIR = Path(__file__).resolve().parent
DATA_DIR = SKILL_DIR / "data"
REFERENCE_FILE = DATA_DIR / "george_church_23andme.txt.gz"
MANUEL_ANCESTRY_FILE = DATA_DIR / "manuel_ancestry.json"
AIMS_PANEL_FILE = SKILL_DIR / "reference" / "aims_panel_1kg.json"
DEMO_PATIENT_FILE = DATA_DIR / "manuel_corpas_23andme.txt.gz"

# --------------------------------------------------------------------------- #
# IBS reference values for context
# --------------------------------------------------------------------------- #

# Kinship coefficient cut-offs for relationship degree, from the KING manual and the PLINK 2
# documentation of --make-king (both citing Manichaikul et al. 2010, PMID 20926424). KING kinship is
# scaled so that a duplicate sample or an identical twin is 0.5, a parent or full sibling about 0.25,
# and a grandparent, aunt, uncle, half-sibling or double first cousin about 0.125.
KINSHIP_DEGREES = [
    (0.354, "duplicate sample or identical twin"),
    (0.177, "first-degree relative (parent, child or full sibling)"),
    (0.0884, "second-degree relative (grandparent, aunt, uncle, half-sibling, niece or nephew)"),
    (0.0442, "third-degree relative (first cousin or similar)"),
]
UNRELATED = "no detectable close relationship (more distant than a first cousin)"

# Below this many usable markers no ancestry estimate is given. 169 are in the bundled panel, and a
# genome-wide consumer array carries nearly all of them; a gene panel or an exome carries few.
MIN_AIMS = 40
MAX_EM_ITERATIONS = 20000

# Below this many autosomal sites called in both files, no kinship coefficient is given. The figure
# is this skill's own floor, not a published threshold: KING is described and validated on
# genome-wide marker sets, and a few hundred shared sites give a coefficient whose sampling error is
# larger than the gap between a first cousin and a stranger. A consumer array pair shares hundreds of
# thousands, so the floor only ever bites on a gene panel or a near-empty intersection.
MIN_KINSHIP_SITES = 5000

CHROMOSOMES = [str(c) for c in range(1, 23)] + ["X", "Y", "MT"]

# --------------------------------------------------------------------------- #
# Parsing helpers (delegated to clawbio.common.parsers)
# --------------------------------------------------------------------------- #


def _parse_genotype_file(filepath: str | Path) -> Tuple[dict, dict]:
    """Parse a genetic data file via the shared parser, detecting its format.

    23andMe, AncestryDNA, MyHeritage and single-sample VCF are recognised by their header.

    Returns:
        genotypes: {rsid: genotype_str}
        positions: {rsid: {"chrom": str, "pos": int}}
    """
    records = parse_genetic_file(str(filepath), fmt="auto")
    return genotypes_to_simple(records), genotypes_to_positions(records)


def _file_format(filepath: str | Path) -> str:
    """The format name the shared parser detects, or "unknown"."""
    try:
        return detect_format(Path(filepath))
    except Exception:
        return "unknown"


VCF_CAVEAT = (
    "A single-sample VCF usually lists only the sites where the sample differs from the reference, "
    "so the sites where both people carry two reference alleles are missing. IBS and kinship are "
    "then computed over a biased subset and both are understated. Use the array export the VCF was "
    "made from, or a gVCF that includes reference blocks."
)


# --------------------------------------------------------------------------- #
# IBS computation
# --------------------------------------------------------------------------- #


def _ibs_at_site(geno_a: str, geno_b: str) -> Optional[int]:
    """Compute IBS (0, 1, or 2) between two genotype calls.

    Two haploid calls (X/Y/MT in a man, MT in anyone) are compared as haploid. A haploid call
    against a diploid one has no IBS: counting it as 0, as this function used to, marked every
    X-chromosome site of a woman compared with a man as sharing no allele and pulled the overall
    score down. Such a pair returns None and the caller leaves the site out.
    """
    if len(geno_a) == 1 and len(geno_b) == 1:
        return 2 if geno_a == geno_b else 0
    if len(geno_a) < 2 or len(geno_b) < 2:
        return None

    a_alleles = list(geno_a[:2])
    b_alleles = list(geno_b[:2])

    # Multiset matching: count shared alleles
    remaining = list(a_alleles)
    match_count = 0
    for b in b_alleles:
        if b in remaining:
            remaining.remove(b)
            match_count += 1
    return match_count


AUTOSOMES = frozenset(str(c) for c in range(1, 23))


def compute_kinship(
    geno_a: dict,
    geno_b: dict,
    positions_a: Optional[dict] = None,
    min_sites: int = MIN_KINSHIP_SITES,
) -> dict:
    """KING-robust kinship coefficient between two genotype dictionaries.

    phi = (N_AaAa - 2 * N_AAaa) / (N_Aa_a + N_Aa_b), over autosomal sites called in both samples,
    where N_AaAa counts sites heterozygous in both, N_AAaa sites where they are opposite
    homozygotes, and N_Aa_x that sample's heterozygous sites (Manichaikul et al. 2010,
    PMID 20926424). No allele frequencies are needed, which is what makes it robust to ancestry.

    Returns the coefficient, the counts behind it, and the relationship degree it implies.
    """
    n_aa_aa = n_hom_opposite = n_het_a = n_het_b = n_sites = 0
    for rsid in set(geno_a) & set(geno_b):
        a, b = geno_a[rsid], geno_b[rsid]
        if len(a) != 2 or len(b) != 2:
            continue  # haploid or no-call: not a diploid genotype pair
        if positions_a is not None and positions_a.get(rsid, {}).get("chrom") not in AUTOSOMES:
            continue  # X, Y and MT are not diploid in everyone
        n_sites += 1
        het_a, het_b = a[0] != a[1], b[0] != b[1]
        n_het_a += het_a
        n_het_b += het_b
        if het_a and het_b:
            n_aa_aa += 1
        elif not het_a and not het_b and a[0] != b[0]:
            n_hom_opposite += 1

    denominator = n_het_a + n_het_b
    if n_sites < min_sites or denominator == 0:
        if n_sites == 0:
            why = "no autosomal sites called in both files"
        elif denominator == 0:
            why = f"no heterozygous site among the {n_sites:,} shared autosomal sites"
        else:
            why = (
                f"only {n_sites:,} autosomal sites called in both files, fewer than the "
                f"{min_sites:,} this estimator needs"
            )
        return {
            "kinship": None,
            "relationship": f"not estimated ({why})",
            "n_sites": n_sites,
            "n_both_het": n_aa_aa,
            "n_opposite_homozygote": n_hom_opposite,
            "ibs0_rate": None,
        }

    kinship = (n_aa_aa - 2 * n_hom_opposite) / denominator
    relationship = UNRELATED
    for cutoff, label in KINSHIP_DEGREES:
        if kinship > cutoff:
            relationship = label
            break
    return {
        "kinship": round(kinship, 5),
        "relationship": relationship,
        "n_sites": n_sites,
        "n_both_het": n_aa_aa,
        "n_opposite_homozygote": n_hom_opposite,
        "ibs0_rate": round(n_hom_opposite / n_sites, 5),
    }


def autosomal_ibs(per_chrom: dict) -> Optional[dict]:
    """IBS over chromosomes 1-22 only.

    The headline IBS score counts every shared site, X, Y and MT included. Those chromosomes are
    not inherited like the autosomes: two men share a Y haplotype by descent from a distant common
    ancestor, everyone shares MT with their mother's line, and an X comparison between a man and a
    woman mixes haploid with diploid calls. Kinship is already computed on autosomes only; this
    gives the same restriction for the descriptive IBS number, instead of leaving the reader to
    work out what the headline figure contains.
    """
    autosomes = [str(c) for c in range(1, 23)]
    shared = sum(per_chrom[c]["n_overlap"] for c in autosomes if c in per_chrom)
    if not shared:
        return None
    weighted = sum(per_chrom[c]["ibs"] * per_chrom[c]["n_overlap"] for c in autosomes
                   if c in per_chrom)
    concordant = sum(per_chrom[c]["n_concordant"] for c in autosomes if c in per_chrom)
    return {"ibs": weighted / shared, "n_overlap": shared, "n_concordant": concordant}


def compute_ibs(
    geno_a: dict,
    geno_b: dict,
    positions_a: Optional[dict] = None,
) -> Tuple[float, int, int, dict]:
    """Compute Identity By State between two genotype dictionaries.

    Returns:
        ibs_score: float in [0, 1]
        n_overlap: number of shared rsIDs
        n_concordant: number of sites with IBS=2
        per_chrom: {chrom: {"ibs": float, "n_overlap": int, "n_concordant": int}}
    """
    # Find overlapping rsIDs
    shared = set(geno_a.keys()) & set(geno_b.keys())

    if not shared:
        return 0.0, 0, 0, {}

    # Per-chromosome accumulators
    chrom_ibs_sum: Dict[str, int] = defaultdict(int)
    chrom_count: Dict[str, int] = defaultdict(int)
    chrom_concordant: Dict[str, int] = defaultdict(int)

    total_ibs = 0
    n_concordant = 0

    n_skipped_ploidy = 0
    counted = set()
    for rsid in shared:
        ibs = _ibs_at_site(geno_a[rsid], geno_b[rsid])
        if ibs is None:
            n_skipped_ploidy += 1
            continue
        counted.add(rsid)
        total_ibs += ibs
        if ibs == 2:
            n_concordant += 1

        # Assign to chromosome
        chrom = "?"
        if positions_a and rsid in positions_a:
            chrom = positions_a[rsid]["chrom"]
        chrom_ibs_sum[chrom] += ibs
        chrom_count[chrom] += 1
        if ibs == 2:
            chrom_concordant[chrom] += 1

    n_overlap = len(counted)
    if n_overlap == 0:
        return 0.0, 0, 0, {}
    ibs_score = total_ibs / (2 * n_overlap)

    # Per-chromosome breakdown
    per_chrom = {}
    for chrom in CHROMOSOMES:
        if chrom in chrom_count and chrom_count[chrom] > 0:
            per_chrom[chrom] = {
                "ibs": chrom_ibs_sum[chrom] / (2 * chrom_count[chrom]),
                "n_overlap": chrom_count[chrom],
                "n_concordant": chrom_concordant[chrom],
            }

    return ibs_score, n_overlap, n_concordant, per_chrom


# --------------------------------------------------------------------------- #
# Ancestry estimation
# --------------------------------------------------------------------------- #


def load_aims_panel(panel_path: Path) -> Tuple[list, list]:
    """Load AIMs panel. Returns (markers, population_names)."""
    panel_path = stage_from_icloud(panel_path)
    with open(panel_path) as f:
        data = json.load(f)
    populations = data["meta"]["populations"]
    markers = data["markers"]
    return markers, populations


def _count_alt_alleles(geno: str, ref: str, alt: str) -> Optional[int]:
    """Count alt alleles in a diploid genotype given ref/alt annotation.

    Returns 0 (hom ref), 1 (het), 2 (hom alt), or None if ambiguous.
    Skips ambiguous complement-pair SNPs (A/T, C/G) to avoid strand errors.
    """
    if len(geno) < 2:
        return None

    complement = {"A": "T", "T": "A", "C": "G", "G": "C"}
    alleles = [geno[0].upper(), geno[1].upper()]
    ref_u = ref.upper()
    alt_u = alt.upper()

    # Skip complement-pair SNPs (A/T or C/G) — strand can't be resolved
    if complement.get(ref_u) == alt_u:
        return None

    # Try direct match
    count = sum(1 for a in alleles if a == alt_u)
    ref_count = sum(1 for a in alleles if a == ref_u)
    if count + ref_count == 2:
        return count

    # Try complement (23andMe may report on minus strand)
    alt_c = complement.get(alt_u, alt_u)
    ref_c = complement.get(ref_u, ref_u)
    count = sum(1 for a in alleles if a == alt_c)
    ref_count = sum(1 for a in alleles if a == ref_c)
    if count + ref_count == 2:
        return count

    return None  # Can't resolve


def estimate_ancestry(
    genotypes: dict,
    aims_panel: list,
    populations: list,
) -> dict:
    """Estimate continental admixture proportions from ancestry-informative markers.

    Each of a sample's two alleles at a marker is taken to come from one of the reference
    populations with probability Q, and EM maximises Q over all markers: the standard
    unsupervised-admixture likelihood with the reference frequencies held fixed, as in
    ADMIXTURE and STRUCTURE with known population frequencies.

    Markers absent from the file, no-calls, and A/T and C/G markers (whose strand a genotype
    call cannot resolve) are left out. With no usable marker the estimate is refused rather
    than returned as a flat split.
    """
    pop_keys = ["afr", "eur", "eas", "sas", "amr"]
    pop_labels = list(populations)
    K = len(pop_keys)

    alt_counts: list[int] = []
    freq_rows: list[list[float]] = []
    n_strand_ambiguous = 0
    for marker in aims_panel:
        rsid = marker["rsid"]
        ref, alt = marker.get("ref", ""), marker.get("alt", "")
        if not ref or not alt:
            continue
        if {ref.upper(), alt.upper()} in ({"A", "T"}, {"C", "G"}):
            n_strand_ambiguous += 1
            continue
        if rsid not in genotypes:
            continue
        count = _count_alt_alleles(genotypes[rsid], ref, alt)
        if count is None:
            continue
        alt_counts.append(count)
        freq_rows.append([marker[k] for k in pop_keys])

    n_aims = len(alt_counts)
    result = {
        "continental": {},
        "n_aims_used": n_aims,
        "n_aims_total": len(aims_panel),
        "n_strand_ambiguous": n_strand_ambiguous,
        "method": "EM admixture over ancestry-informative markers (allele-level, fixed reference frequencies)",
    }
    if n_aims < MIN_AIMS:
        # A handful of markers cannot separate five continents; a number here would be noise.
        result["method"] = (
            f"not estimated: {n_aims} usable ancestry-informative markers, fewer than the {MIN_AIMS} "
            "this skill requires. Check that the file is a genome-wide array export."
        )
        return result

    g = np.array(alt_counts, dtype=float)
    f = np.clip(np.array(freq_rows, dtype=float), 1e-4, 1 - 1e-4)

    Q = np.full(K, 1.0 / K)
    converged = False
    for _ in range(MAX_EM_ITERATIONS):
        alt_weight = f * Q
        ref_weight = (1.0 - f) * Q
        from_alt = g[:, None] * alt_weight / alt_weight.sum(axis=1, keepdims=True)
        from_ref = (2.0 - g)[:, None] * ref_weight / ref_weight.sum(axis=1, keepdims=True)
        Q_new = (from_alt + from_ref).sum(axis=0) / (2 * n_aims)
        if np.abs(Q_new - Q).max() < 1e-6:
            Q = Q_new
            converged = True
            break
        Q = Q_new

    if not converged:
        print(
            f"WARNING: EM admixture did not converge in {MAX_EM_ITERATIONS} iterations; "
            "ancestry proportions may be unreliable.",
            file=sys.stderr,
        )
    result["continental"] = {pop_labels[k]: round(float(Q[k]), 4) for k in range(K)}
    result["converged"] = converged
    return result


# --------------------------------------------------------------------------- #
# Visualisation
# --------------------------------------------------------------------------- #


def plot_chromosome_ibs(per_chrom: dict, output_path: Path) -> None:
    """Bar chart of IBS score per chromosome."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    chroms = [c for c in CHROMOSOMES if c in per_chrom]
    scores = [per_chrom[c]["ibs"] for c in chroms]
    overlaps = [per_chrom[c]["n_overlap"] for c in chroms]

    fig, ax1 = plt.subplots(figsize=(14, 5))
    bars = ax1.bar(chroms, scores, color="#2196F3", alpha=0.8, label="IBS score")
    ax1.set_xlabel("Chromosome")
    ax1.set_ylabel("IBS Score", color="#2196F3")
    ax1.set_ylim(0.5, 1.0)
    ax1.tick_params(axis="y", labelcolor="#2196F3")

    ax2 = ax1.twinx()
    ax2.plot(chroms, overlaps, "o-", color="#FF5722", alpha=0.7, label="Overlap count")
    ax2.set_ylabel("SNPs overlapping", color="#FF5722")
    ax2.tick_params(axis="y", labelcolor="#FF5722")

    ax1.set_title("Identity By State — Per Chromosome")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_ancestry_composition(
    user_ancestry: dict,
    reference_name: str,
    reference_ancestry: dict,
    output_path: Path,
) -> None:
    """Side-by-side stacked horizontal bar: user vs reference ancestry."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    pops = list(user_ancestry.keys())
    user_vals = [user_ancestry[p] for p in pops]
    ref_vals = [reference_ancestry.get(p, 0) for p in pops]

    colors = ["#2196F3", "#4CAF50", "#FF9800", "#9C27B0", "#F44336", "#607D8B"]
    while len(colors) < len(pops):
        colors.append("#888888")

    fig, ax = plt.subplots(figsize=(10, 4))

    y_positions = [1, 0]
    labels = ["You", reference_name]

    for i, (vals, y) in enumerate(zip([user_vals, ref_vals], y_positions)):
        left = 0
        for j, (pop, val) in enumerate(zip(pops, vals)):
            bar = ax.barh(y, val, left=left, color=colors[j], edgecolor="white", height=0.5)
            if val > 0.05:
                ax.text(
                    left + val / 2, y, f"{pop}\n{val:.1%}",
                    ha="center", va="center", fontsize=7, fontweight="bold", color="white",
                )
            left += val

    ax.set_yticks(y_positions)
    ax.set_yticklabels(labels, fontsize=12)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Proportion")
    ax.set_title("Ancestry Composition — You vs Reference")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_ancestry_pie(ancestry: dict, output_path: Path) -> None:
    """Pie chart of ancestry composition."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    pops = [p for p, v in ancestry.items() if v > 0.005]
    vals = [ancestry[p] for p in pops]
    colors = ["#2196F3", "#4CAF50", "#FF9800", "#9C27B0", "#F44336", "#607D8B"]
    while len(colors) < len(pops):
        colors.append("#888888")

    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        vals, labels=pops, autopct="%1.1f%%", colors=colors[:len(pops)],
        pctdistance=0.8, startangle=90,
    )
    for t in autotexts:
        t.set_fontsize(9)
    ax.set_title("Your Estimated Ancestry Composition")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_kinship_context(kinship: dict, output_path: Path) -> None:
    """Gauge showing the kinship estimate against the published relationship cut-offs."""
    if kinship.get("kinship") is None:
        return
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    value = kinship["kinship"]
    fig, ax = plt.subplots(figsize=(12, 3))
    for cutoff, label in KINSHIP_DEGREES:
        ax.axvline(cutoff, color="#BDBDBD", linestyle="--", alpha=0.6)
        ax.text(cutoff, 1.15, f"{label.split(' (')[0]}\n({cutoff})", ha="center", va="bottom", fontsize=6)

    ax.axvline(value, color="#F44336", linewidth=3, label=f"Estimate: {value:.5f}")
    ax.scatter([value], [0.5], color="#F44336", s=200, zorder=5)
    ax.set_xlim(min(-0.02, value - 0.02), 0.55)
    ax.set_ylim(0, 1.5)
    ax.set_yticks([])
    ax.set_xlabel("KING-robust kinship coefficient")
    ax.set_title("Relationship: kinship against published cut-offs")
    ax.legend(loc="lower right", fontsize=10)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
# Report generation
# --------------------------------------------------------------------------- #


def _interpret_ibs(score: float) -> str:
    """Return a human-readable interpretation of the IBS score."""
    for i, ref in enumerate(IBS_REFERENCE):
        if score >= ref["ibs"]:
            if i == 0:
                return f"Your IBS score ({score:.4f}) is consistent with **{ref['relationship'].lower()}**."
            prev = IBS_REFERENCE[i - 1]
            return (
                f"Your IBS score ({score:.4f}) falls between "
                f"**{ref['relationship'].lower()}** ({ref['ibs']:.3f}) and "
                f"**{prev['relationship'].lower()}** ({prev['ibs']:.3f})."
            )
    last = IBS_REFERENCE[-1]
    return (
        f"Your IBS score ({score:.4f}) is below typical "
        f"**{last['relationship'].lower()}** ({last['ibs']:.3f}), "
        f"suggesting distant or cross-continental ancestry."
    )


def reference_label(reference_path: Path) -> str:
    """How to name the reference in the report: only the bundled file is George Church."""
    try:
        if Path(reference_path).resolve() == REFERENCE_FILE.resolve():
            return "George Church (PGP-1, hu43860C)"
    except OSError:
        pass
    return Path(reference_path).name


def generate_report(
    input_path: Path,
    reference_path: Path,
    ibs_score: float,
    n_overlap: int,
    n_concordant: int,
    per_chrom: dict,
    user_ancestry: dict,
    manuel_ancestry: dict,
    figures: dict,
    output_dir: Path,
    is_demo: bool,
    kinship: dict | None = None,
    reference_ancestry: dict | None = None,
    input_format: str = "23andme",
    reference_format: str = "23andme",
) -> str:
    """Generate the genome comparison markdown report."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    input_hash = sha256_hex(str(input_path)) if input_path.exists() else "n/a"
    ref_hash = sha256_hex(str(reference_path)) if reference_path.exists() else "n/a"

    # Ancestry flat for display
    continental = user_ancestry.get("continental", {})
    top_pop = max(continental, key=continental.get) if continental else None
    top_pct = continental.get(top_pop, 0) * 100 if top_pop else 0
    kinship = kinship or {}

    lines = []
    lines.append("# Genome Comparison Report")
    lines.append("")
    lines.append(f"**Date**: {now}  ")
    lines.append(f"**Reference**: {reference_label(reference_path)}  ")
    if is_demo:
        lines.append("**Input**: Manuel Corpas ([PGP-UK uk6D0CFA](https://my.personalgenomes.org.uk/profile/uk6D0CFA), Corpasome, demo mode)  ")
    else:
        lines.append(f"**Input**: {input_path.name}  ")
    lines.append("")

    # Summary box
    lines.append("## Summary")
    lines.append("")
    lines.append(f"| Metric | Value |")
    lines.append(f"|--------|-------|")
    lines.append(f"| **IBS Score** | {ibs_score:.4f} |")
    lines.append(f"| **SNPs Overlapping** | {n_overlap:,} |")
    lines.append(
        f"| **Genotypes Identical (IBS=2)** | {n_concordant:,} ({n_concordant/n_overlap*100:.1f}%) |"
        if n_overlap else "| **Genotypes Identical (IBS=2)** | no shared SNP |"
    )
    lines.append(
        f"| **Kinship (KING-robust)** | {kinship['kinship']:.5f} |" if kinship.get("kinship") is not None
        else "| **Kinship (KING-robust)** | not estimated |"
    )
    lines.append(f"| **Relationship** | {kinship.get('relationship', 'not estimated')} |")
    lines.append(
        f"| **Top Ancestry** | {top_pop} ({top_pct:.1f}%) |" if top_pop
        else "| **Top Ancestry** | not estimated |"
    )
    lines.append(f"| **AIMs Used** | {user_ancestry.get('n_aims_used', 0)} / {user_ancestry.get('n_aims_total', 0)} |")
    lines.append("")

    vcf_files = [
        name for name, fmt in ((input_path.name, input_format), (reference_label(reference_path), reference_format))
        if fmt == "vcf"
    ]
    if vcf_files:
        lines.append(f"> **{' and '.join(vcf_files)} came in as VCF.** {VCF_CAVEAT}")
        lines.append("")

    lines.append("## Relationship")
    lines.append("")
    if kinship.get("kinship") is None:
        lines.append(f"Relationship: {kinship.get('relationship', 'not estimated')}.")
    else:
        lines.append(
            f"The KING-robust kinship coefficient is **{kinship['kinship']:.5f}** over "
            f"{kinship['n_sites']:,} autosomal sites called in both files, which means "
            f"**{kinship['relationship']}**."
        )
        lines.append("")
        lines.append("| Quantity | Value |")
        lines.append("|---|---|")
        lines.append(f"| Sites heterozygous in both | {kinship['n_both_het']:,} |")
        lines.append(f"| Sites where they are opposite homozygotes (IBS0) | {kinship['n_opposite_homozygote']:,} ({kinship['ibs0_rate']*100:.2f}%) |")
        lines.append("")
        lines.append("| Kinship | Relationship |")
        lines.append("|---|---|")
        for cutoff, label in KINSHIP_DEGREES:
            marker = " **<--**" if kinship["kinship"] > cutoff else ""
            lines.append(f"| above {cutoff} | {label}{marker} |")
        below = " **<--**" if kinship["kinship"] <= KINSHIP_DEGREES[-1][0] else ""
        lines.append(f"| {KINSHIP_DEGREES[-1][0]} or below | {UNRELATED}{below} |")
        lines.append("")
        lines.append(
            "Cut-offs from the KING manual and PLINK 2's `--make-king`, both citing "
            "[Manichaikul et al. 2010](https://pubmed.ncbi.nlm.nih.gov/20926424/). Kinship is scaled so that "
            "a duplicate or identical twin is 0.5 and a parent or full sibling about 0.25. KING-robust "
            "underestimates kinship when two people's ancestries differ, so a relative with very different "
            "ancestry can be missed; it does not report relatives who are not there."
        )
    lines.append("")

    # Genome-wide similarity
    lines.append("## Genome-Wide Similarity (IBS)")
    lines.append("")
    lines.append(
        f"Across {n_overlap:,} shared SNPs the two files share {ibs_score*100:.2f}% of their alleles "
        f"(IBS {ibs_score:.4f}), and {n_concordant:,} genotypes are identical. **This number does not say "
        "how related two people are.** Most human variation is shared, so any two people score in a narrow "
        "band near 0.7 on a consumer array; use the kinship coefficient above for relatedness, and the "
        "ancestry estimate below for population background. The exact value also depends on which SNPs "
        "the two files have in common, so values from different arrays are not comparable."
    )
    lines.append("")
    auto = autosomal_ibs(per_chrom)
    if auto is not None and auto["n_overlap"] != n_overlap:
        lines.append(
            f"That figure counts every shared site, X, Y and MT included. Over the autosomes alone "
            f"({auto['n_overlap']:,} sites) it is {auto['ibs']:.4f}. The kinship coefficient above "
            "uses autosomes only, because the sex chromosomes and mitochondrial DNA are not "
            "inherited the way the estimator assumes."
        )
        lines.append("")

    # Chromosome breakdown
    lines.append("## Chromosome Breakdown")
    lines.append("")
    lines.append("| Chr | SNPs | IBS Score | Identical (IBS=2) |")
    lines.append("|-----|------|-----------|-------------------|")
    for chrom in CHROMOSOMES:
        if chrom in per_chrom:
            c = per_chrom[chrom]
            lines.append(
                f"| {chrom} | {c['n_overlap']:,} | {c['ibs']:.4f} | {c['n_concordant']:,} |"
            )
    lines.append("")

    if "chromosome_ibs" in figures:
        lines.append(f"![Chromosome IBS](figures/{figures['chromosome_ibs']})")
        lines.append("")

    # Ancestry composition
    lines.append("## Ancestry Composition")
    lines.append("")
    lines.append("### Your Estimated Ancestry")
    lines.append("")
    if continental:
        lines.append("| Population | Proportion |")
        lines.append("|------------|-----------|")
        for pop in sorted(continental, key=continental.get, reverse=True):
            pct = continental[pop] * 100
            lines.append(f"| {pop} | {pct:.1f}% |")
        lines.append("")
        lines.append(
            f"Estimated from {user_ancestry.get('n_aims_used', 0)} of the panel's "
            f"{user_ancestry.get('n_aims_total', 0)} ancestry-informative markers "
            f"({user_ancestry.get('n_strand_ambiguous', 0)} are A/T or C/G and are always skipped). "
            "These are five continental groups, not countries or ethnicities: a few per cent of a "
            "continent you did not expect is within this panel's noise, and recent admixture cannot be "
            "told apart from shared deep ancestry."
        )
    else:
        lines.append(f"No ancestry estimate: {user_ancestry.get('method', 'not estimated')}")
    lines.append("")
    lines.append("")

    if "ancestry_pie" in figures:
        lines.append(f"![Ancestry Pie](figures/{figures['ancestry_pie']})")
        lines.append("")

    # In demo mode, show known ground truth for validation
    if is_demo and manuel_ancestry:
        mc = manuel_ancestry.get("ancestry_composition", {})
        lines.append("### Ground Truth — Manuel Corpas (23andMe Ancestry Report)")
        lines.append("")
        lines.append(
            "*Since this demo uses Manuel Corpas as the input, we can compare "
            "the estimation above against his actual 23andMe ancestry report:*"
        )
        lines.append("")
        lines.append("| Region | Proportion |")
        lines.append("|--------|-----------|")
        for region, data in mc.items():
            if isinstance(data, dict):
                total = data.get("total", 0)
                lines.append(f"| **{region}** | **{total*100:.1f}%** |")
                for sub, val in data.items():
                    if sub == "total":
                        continue
                    if isinstance(val, dict):
                        lines.append(f"| &emsp;{sub} | {val.get('total', 0)*100:.1f}% |")
                        for subsub, vv in val.items():
                            if subsub == "total":
                                continue
                            lines.append(f"| &emsp;&emsp;{subsub} | {vv*100:.1f}% |")
                    else:
                        lines.append(f"| &emsp;{sub} | {val*100:.1f}% |")
            else:
                lines.append(f"| **{region}** | **{data*100:.1f}%** |")
        lines.append("")

        hg = manuel_ancestry.get("haplogroups", {})
        if hg:
            lines.append(f"**Maternal haplogroup**: {hg.get('maternal', '?')}  ")
            lines.append(f"**Paternal haplogroup**: {hg.get('paternal', '?')}  ")
            lines.append("")

        neanderthal = manuel_ancestry.get("neanderthal", {})
        if neanderthal:
            lines.append(f"**Neanderthal**: {neanderthal.get('description', '')}  ")
            lines.append("")

    if "ancestry_composition" in figures:
        lines.append(f"![Ancestry Comparison](figures/{figures['ancestry_composition']})")
        lines.append("")
        lines.append(
            f"*The right-hand bar is {reference_label(reference_path)}, the file this run compared "
            "against. Those proportions describe the reference, not the input.*"
        )
        lines.append("")

    lines.append("## About the Reference Genome")
    lines.append("")
    if reference_label(reference_path).startswith("George Church"):
        lines.append(
            "**George Church** (hu43860C) is PGP-1 — the first participant in the "
            "[Personal Genome Project](https://pgp.med.harvard.edu/). He is a professor "
            "of genetics at Harvard Medical School and a pioneer of genomics. His 23andMe "
            "data is CC0 public domain and declares build 36 in its own header."
        )
    else:
        lines.append(
            f"The comparison was made against `{reference_path.name}`, supplied with `--reference`. "
            "Nothing is known here about whose genome it is or which array produced it; the counts "
            "above describe this pair of files and nothing more."
        )
    lines.append("")

    # Methods
    lines.append("## Methods")
    lines.append("")
    lines.append(
        "**IBS (Identity By State)**: For each SNP present in both files, alleles are "
        "compared. IBS per site = number of shared alleles (0, 1, or 2). Overall IBS = "
        "sum(per-site IBS) / (2 * N). Range: 0.0 (no alleles shared) to 1.0 (identical)."
    )
    lines.append("")
    lines.append(
        "**Ancestry estimation**: EM admixture over the 169 ancestry-informative markers of "
        "Kidd et al. 2014 (PMID 24508742) and Kosoy et al. 2009 (PMID 18683858), with 1000 Genomes "
        "Phase 3 superpopulation allele frequencies held fixed. Run over all 2,504 Phase 3 samples, "
        "the top group is the sample's own label for 100% of EUR and EAS, 99.5% of AFR, 98.4% of "
        "SAS and 68.0% of AMR samples, whose ancestry is genuinely mixed; that measurement is "
        "in-sample, since those same samples supplied the frequencies, so it is an upper bound. "
        "It is an estimate from 169 markers, not a replacement for ADMIXTURE or RFMix on "
        "genome-wide data."
    )
    lines.append("")
    lines.append(
        "**Kinship**: KING-robust coefficient over autosomal sites called in both files "
        "(Manichaikul et al. 2010, PMID 20926424). It uses no allele frequencies, so population "
        "structure does not inflate it."
    )
    lines.append("")

    # Disclaimer
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(
        "*ClawBio is a research and educational tool. It is not a medical device and "
        "does not provide clinical diagnoses. Consult a healthcare professional before "
        "making any medical decisions.*"
    )
    lines.append("")

    # Reproducibility
    lines.append("## Reproducibility")
    lines.append("")
    lines.append(f"- Input checksum: `{input_hash}`")
    lines.append(f"- Reference checksum: `{ref_hash}`")
    lines.append(f"- Generated: {now}")
    lines.append("")

    report_text = "\n".join(lines)

    # Write report
    report_path = output_dir / "report.md"
    report_path.write_text(report_text, encoding="utf-8")

    return report_text


# --------------------------------------------------------------------------- #
# Main pipeline
# --------------------------------------------------------------------------- #


def run_comparison(
    input_path: Path,
    output_dir: Path,
    reference_path: Optional[Path] = None,
    aims_path: Optional[Path] = None,
    no_figures: bool = False,
    is_demo: bool = False,
) -> dict:
    """Run full genome comparison pipeline."""
    repro_args: list = ["--demo"] if is_demo else ["--input", ReproPath(input_path, anchor="auto")]
    if reference_path is not None:
        repro_args += ["--reference", ReproPath(reference_path, anchor="auto")]
    if aims_path is not None:
        repro_args += ["--aims-panel", ReproPath(aims_path, anchor="auto")]
    if no_figures:
        repro_args.append("--no-figures")
    repro_args += ["--output", ReproPath(output_dir / "replay", anchor="output_dir")]

    if reference_path is None:
        reference_path = REFERENCE_FILE
    if aims_path is None:
        aims_path = AIMS_PANEL_FILE

    # Diagnostic logging
    print(f"  [diag] SKILL_DIR = {SKILL_DIR}", file=sys.stderr)
    print(f"  [diag] DATA_DIR  = {DATA_DIR}", file=sys.stderr)
    print(f"  [diag] input     = {input_path} (exists={input_path.exists()})", file=sys.stderr)
    print(f"  [diag] reference = {reference_path} (exists={reference_path.exists()})", file=sys.stderr)
    print(f"  [diag] aims      = {aims_path} (exists={aims_path.exists()})", file=sys.stderr)
    print(f"  [diag] output    = {output_dir}", file=sys.stderr)
    print(f"  [diag] numpy     = {np.__version__}", file=sys.stderr)
    try:
        import matplotlib
        print(f"  [diag] matplotlib = {matplotlib.__version__}", file=sys.stderr)
    except ImportError:
        print(f"  [diag] matplotlib = NOT INSTALLED", file=sys.stderr)

    output_dir.mkdir(parents=True, exist_ok=True)
    fig_dir = output_dir / "figures"
    if not no_figures:
        fig_dir.mkdir(parents=True, exist_ok=True)

    # Parse both genomes
    input_format = _file_format(input_path)
    reference_format = _file_format(reference_path)
    for name, fmt in ((input_path.name, input_format), (reference_path.name, reference_format)):
        if fmt == "vcf":
            print(f"  Warning: {name} is a VCF. {VCF_CAVEAT}")

    print(f"  Parsing input: {input_path.name} ({input_format})")
    user_geno, user_pos = _parse_genotype_file(input_path)
    print(f"    {len(user_geno):,} SNPs loaded")

    print(f"  Parsing reference: {reference_path.name} ({reference_format})")
    ref_geno, ref_pos = _parse_genotype_file(reference_path)
    print(f"    {len(ref_geno):,} SNPs loaded")

    # Compute IBS
    print("  Computing IBS...")
    ibs_score, n_overlap, n_concordant, per_chrom = compute_ibs(
        user_geno, ref_geno, user_pos
    )
    print(f"    IBS = {ibs_score:.4f} across {n_overlap:,} shared SNPs")

    print("  Computing kinship...")
    kinship = compute_kinship(user_geno, ref_geno, user_pos)
    print(f"    kinship = {kinship['kinship']} ({kinship['relationship']})")

    # Estimate ancestry
    print("  Estimating ancestry...")
    aims_panel, populations = load_aims_panel(aims_path)
    user_ancestry = estimate_ancestry(user_geno, aims_panel, populations)
    print(f"    Used {user_ancestry['n_aims_used']}/{user_ancestry['n_aims_total']} AIMs")
    for pop, pct in sorted(
        user_ancestry["continental"].items(), key=lambda x: -x[1]
    ):  # empty when the estimate was refused
        print(f"    {pop}: {pct*100:.1f}%")

    reference_ancestry = estimate_ancestry(ref_geno, aims_panel, populations)

    # Load Manuel's known ancestry
    manuel_ancestry = {}
    if MANUEL_ANCESTRY_FILE.exists():
        cached_ancestry = stage_from_icloud(MANUEL_ANCESTRY_FILE)
        with open(cached_ancestry) as f:
            manuel_ancestry = json.load(f)

    # Generate figures
    figures = {}
    if not no_figures:
        try:
            plot_chromosome_ibs(per_chrom, fig_dir / "chromosome_ibs.png")
            figures["chromosome_ibs"] = "chromosome_ibs.png"

            if user_ancestry["continental"]:
                plot_ancestry_pie(user_ancestry["continental"], fig_dir / "ancestry_pie.png")
                figures["ancestry_pie"] = "ancestry_pie.png"

            plot_kinship_context(kinship, fig_dir / "kinship_context.png")
            if (fig_dir / "kinship_context.png").exists():
                figures["kinship_context"] = "kinship_context.png"

            # Side-by-side: the two files put through the same estimator. The earlier version
            # mapped the demo input's own 23andMe regions onto continents by hand ("Western
            # Asian & North African" to AMR, "Unassigned" to SAS) and plotted them as the
            # reference, so the figure named Manuel Corpas whatever the two files were.
            if user_ancestry["continental"] and reference_ancestry.get("continental"):
                plot_ancestry_composition(
                    user_ancestry["continental"],
                    reference_label(reference_path),
                    reference_ancestry["continental"],
                    fig_dir / "ancestry_comparison.png",
                )
                figures["ancestry_composition"] = "ancestry_comparison.png"
        except Exception as e:
            print(f"  Warning: figure generation failed: {e}")

    # Generate report
    print("  Generating report...")
    generate_report(
        input_path=input_path,
        reference_path=reference_path,
        ibs_score=ibs_score,
        n_overlap=n_overlap,
        n_concordant=n_concordant,
        per_chrom=per_chrom,
        user_ancestry=user_ancestry,
        manuel_ancestry=manuel_ancestry,
        figures=figures,
        output_dir=output_dir,
        is_demo=is_demo,
        kinship=kinship,
        reference_ancestry=reference_ancestry,
        input_format=input_format,
        reference_format=reference_format,
    )

    # Write structured result.json
    continental = user_ancestry.get("continental", {})
    top_pop = max(continental, key=continental.get) if continental else None
    write_result_json(
        output_dir=output_dir,
        skill="genome-compare",
        version="0.2.0",
        summary={
            "ibs_score": ibs_score,
            "n_overlap": n_overlap,
            "n_concordant": n_concordant,
            "kinship": kinship["kinship"],
            "relationship": kinship["relationship"],
            "top_ancestry": top_pop,
            "input_format": input_format,
            "reference_format": reference_format,
        },
        data={
            "ibs_score": ibs_score,
            # The headline score counts X, Y and MT too; this one does not. See autosomal_ibs.
            "ibs_autosomal": autosomal_ibs(per_chrom),
            "kinship": kinship,
            "per_chrom": per_chrom,
            "ancestry": user_ancestry,
            # The reference genome's own estimate is deliberately not in result.json: a reader of
            # the file cannot tell whose percentages they are, and a run that refused to estimate
            # the input's ancestry would still carry a five-way breakdown of someone else.
            "reference_ancestry_top_group": (
                max(reference_ancestry["continental"], key=reference_ancestry["continental"].get)
                if reference_ancestry.get("continental") else None
            ),
        },
        input_checksum=sha256_hex(str(input_path)),
    )

    # Reproducibility bundle
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/genome-compare/genome_compare.py"),
            args=repro_args,
            comment="Replay the genome comparison",
        ),
        repo_root=_PROJECT_ROOT,
    )
    env_path = write_environment_yml(
        output_dir, "clawbio-genome-compare", [], ["numpy>=1.24", "matplotlib>=3.7"]
    )
    outputs = [output_dir / "report.md", output_dir / "result.json", env_path]
    outputs += [fig_dir / name for name in figures.values()]
    write_checksums(outputs, output_dir, anchor=output_dir)

    return {
        "ibs_score": ibs_score,
        "n_overlap": n_overlap,
        "n_concordant": n_concordant,
        "kinship": kinship,
        "per_chrom": per_chrom,
        "ancestry": user_ancestry,
        "figures": figures,
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def run_summary(
    input_path: Path,
    reference_path: Optional[Path] = None,
    is_demo: bool = False,
) -> str:
    """Run IBS comparison and return a concise text summary (no files).

    Uses Manuel's verified 23andMe ancestry for the demo. The IBS score
    is computed directly from genotype data and is accurate.
    """
    if reference_path is None:
        reference_path = REFERENCE_FILE

    user_geno, user_pos = _parse_genotype_file(input_path)
    ref_geno, _ = _parse_genotype_file(reference_path)

    ibs_score, n_overlap, n_concordant, per_chrom = compute_ibs(
        user_geno, ref_geno, user_pos
    )
    kinship = compute_kinship(user_geno, ref_geno, user_pos)

    # Load Manuel's verified ancestry
    manuel_ancestry = {}
    if MANUEL_ANCESTRY_FILE.exists():
        cached = stage_from_icloud(MANUEL_ANCESTRY_FILE)
        with open(cached) as f:
            manuel_ancestry = json.load(f)

    lines = []
    lines.append("GENOME COMPARISON RESULTS")
    lines.append("")
    if is_demo:
        lines.append("Subject: Manuel Corpas (PGP-UK uk6D0CFA)")
    else:
        lines.append(f"Subject: {input_path.name}")
    lines.append(f"Reference: {reference_label(reference_path)}")
    if reference_label(reference_path).startswith("George Church"):
        lines.append("  Founder of the Personal Genome Project,")
        lines.append("  professor of genetics at Harvard Medical School.")
    lines.append("")
    for name, path in (("Input", input_path), ("Reference", reference_path)):
        if _file_format(path) == "vcf":
            lines.append(f"WARNING: {name} is a VCF. {VCF_CAVEAT}")
            lines.append("")
    lines.append("== RELATIONSHIP ==")
    if kinship["kinship"] is None:
        lines.append(kinship["relationship"])
    else:
        lines.append(f"KING-robust kinship: {kinship['kinship']:.5f} over {kinship['n_sites']:,} autosomal sites")
        lines.append(f"Inferred: {kinship['relationship']}")
    lines.append("")
    lines.append("== GENOME-WIDE SIMILARITY ==")
    lines.append(f"IBS Score: {ibs_score:.4f} ({ibs_score*100:.1f}% of alleles shared)")
    lines.append(f"SNPs compared: {n_overlap:,}")
    if n_overlap:
        lines.append(f"Identical genotypes: {n_concordant:,} ({n_concordant/n_overlap*100:.1f}%)")
    else:
        lines.append("The two files share no SNP, so there is nothing to compare.")
    lines.append("IBS does not measure relatedness: any two people score near 0.7 on a consumer array.")
    lines.append("")

    panel, populations = load_aims_panel(AIMS_PANEL_FILE)
    estimate = estimate_ancestry(user_geno, panel, populations)
    lines.append("== ANCESTRY (estimated from this file) ==")
    if estimate["continental"]:
        for pop, share in sorted(estimate["continental"].items(), key=lambda kv: -kv[1]):
            lines.append(f"{pop}: {share*100:.1f}%")
        lines.append(
            f"From {estimate['n_aims_used']} of {estimate['n_aims_total']} ancestry-informative "
            "markers; five continental groups, not countries."
        )
    else:
        lines.append(estimate["method"])
    lines.append("")

    ac = manuel_ancestry.get("ancestry_composition", {})
    if ac and is_demo:
        lines.append("== ANCESTRY (23andMe verified) ==")
        for region, data in ac.items():
            total = data.get("total", data) if isinstance(data, dict) else data
            pct = total * 100 if isinstance(total, float) and total <= 1.0 else total
            if pct >= 0.1:
                lines.append(f"{region}: {pct:.1f}%")
                if isinstance(data, dict):
                    for sub, sub_data in data.items():
                        if sub == "total":
                            continue
                        st = sub_data.get("total", sub_data) if isinstance(sub_data, dict) else sub_data
                        sp = st * 100 if isinstance(st, float) and st <= 1.0 else st
                        if sp >= 0.1:
                            lines.append(f"  {sub}: {sp:.1f}%")
        lines.append("")
        hg = manuel_ancestry.get("haplogroups", {})
        if hg:
            lines.append(f"Maternal haplogroup: {hg.get('maternal', 'unknown')}")
            lines.append(f"Paternal haplogroup: {hg.get('paternal', 'unknown')}")
        neanderthal = manuel_ancestry.get("neanderthal", "")
        if isinstance(neanderthal, dict):
            lines.append(f"Neanderthal: {neanderthal.get('description', '')}")
        elif neanderthal:
            lines.append(f"Neanderthal: {neanderthal}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="ClawBio Genome Comparator: compare your genome to George Church (PGP-1)"
    )
    parser.add_argument("--input", "-i", help="Path to your 23andMe/AncestryDNA file")
    parser.add_argument(
        "--reference", "-r", default=None,
        help="Reference genome file (default: George Church PGP-1)"
    )
    parser.add_argument("--output", "-o", help="Output directory (enables full report + figures)")
    parser.add_argument("--demo", action="store_true", help="Run with Manuel Corpas as input (demo)")
    parser.add_argument("--aims-panel", default=None, help="Path to AIMs panel JSON")
    parser.add_argument("--no-figures", action="store_true", help="Skip figure generation")
    args = parser.parse_args()

    if args.demo and args.input:
        parser.error(
            "--demo and --input cannot be combined: --demo runs the bundled demo genome, so your "
            "own file would be ignored. Drop --demo to analyse your file."
        )
    if args.demo:
        input_path = DEMO_PATIENT_FILE
    elif args.input:
        input_path = Path(args.input)
    else:
        parser.error("Provide --input or --demo")
        return

    if not Path(input_path).exists():
        print(f"Error: input file not found: {input_path}")
        sys.exit(1)

    # Default: print summary text to stdout (no files)
    # If --output is given: produce full report + figures
    if not args.output:
        reference = Path(args.reference) if args.reference else None
        text = run_summary(Path(input_path), reference, is_demo=args.demo)
        print(text)
        sys.exit(0)

    output_dir = Path(args.output)
    reference = Path(args.reference) if args.reference else None
    aims = Path(args.aims_panel) if args.aims_panel else None

    result = run_comparison(
        input_path=Path(input_path),
        output_dir=output_dir,
        reference_path=reference,
        aims_path=aims,
        no_figures=args.no_figures,
        is_demo=args.demo,
    )

    print(f"\n  Done. Report at: {output_dir / 'report.md'}")
    sys.exit(0)


if __name__ == "__main__":
    import gzip as _gzip
    import traceback
    try:
        main()
    except (ValueError, _gzip.BadGzipFile, UnicodeDecodeError, PermissionError, IsADirectoryError) as exc:
        # An unreadable or unrecognised input file is the user's problem to fix, not a crash to
        # report: a traceback through gzip or the format detector tells them nothing they can act on.
        print(f"Error: {exc}", file=sys.stderr)
        if isinstance(exc, _gzip.BadGzipFile):
            print(
                "The file ends in .gz but is not gzip-compressed. Pass the uncompressed file, or "
                "re-compress it with gzip.",
                file=sys.stderr,
            )
        elif isinstance(exc, UnicodeDecodeError):
            print(
                "The file is not text. A 23andMe or AncestryDNA export is a tab-separated text "
                "file, optionally gzipped; a VCF is text too.",
                file=sys.stderr,
            )
        sys.exit(1)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)
