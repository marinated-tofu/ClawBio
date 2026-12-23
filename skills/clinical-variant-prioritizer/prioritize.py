"""Prioritisation engine for clinical-variant-prioritizer.

Reads a person's genotype at each locus of a small curated panel, then sorts what
is carried by what it means for that person: inheritance and zygosity first, then
ClinVar, then gnomAD frequency. The filtering idea is that of Corpas et al. 2021
(Front Genet 12:535123).

ClinVar and gnomAD are not queried per call. The panel file carries them, so the
same genotypes always give the same answer.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}

# Lower rank = higher clinical priority (shown first).
CATEGORY_RANK = {
    "affected": 0,
    "actionable": 1,
    "carrier": 2,
    "uncertain": 3,
    "benign": 4,
    "reference": 5,
}

# Below this frequency, a SNP-array genotype call is unreliable enough to say so.
RARE_AF = 0.001
ARRAY_NOTE = (
    "If this came from a SNP array, it may well be a false positive: sequencing confirmed only 16% of "
    "array heterozygous calls for variants below 0.001% frequency, and 4.2% of calls for pathogenic "
    "BRCA1/BRCA2 variants (Weedon et al. 2021, PMC7879796)."
)

_FINDING_FIELDS = (
    "id", "rsid", "gene", "hgvs_c", "hgvs_p", "consequence",
    "clinvar_significance", "clinvar_review", "clinvar_id", "gnomad_af", "vep",
    "condition", "inheritance", "panels", "source", "note_source",
)
_REQUIRED = ("id", "ref_allele", "alt_allele", "gene", "clinvar_significance", "inheritance")
_NO_CALL = {"", "-", ".", "0", "N"}


def load_panel(path: str | Path) -> list[dict]:
    """Read a panel file. Raises ValueError naming the entry when one is unusable."""
    with open(path, encoding="utf-8") as fh:
        panel = json.load(fh)
    if not isinstance(panel, list) or not panel:
        raise ValueError(f"Panel {path} must be a non-empty JSON list of loci")
    seen: set[str] = set()
    for i, entry in enumerate(panel):
        missing = [k for k in _REQUIRED if not (isinstance(entry, dict) and entry.get(k))]
        if missing:
            raise ValueError(f"Panel {path}, entry {i + 1}: missing {', '.join(missing)}")
        if entry["id"] in seen:
            raise ValueError(f"Panel {path}: {entry['id']} is listed twice")
        seen.add(entry["id"])
    return panel


def split_genotype(genotype: str) -> list[str] | None:
    """Return the two called alleles, [] for a no-call, or None when unreadable.

    Accepts "CT", "C/T", "C|T", and full-length alleles such as "ATCT/A".
    """
    g = str(genotype if genotype is not None else "").strip().upper()
    parts = re.split(r"[/|]", g) if re.search(r"[/|]", g) else list(g)
    parts = [p.strip() for p in parts]
    if any(p.isdigit() and p != "0" for p in parts):
        return None  # VCF allele numbers: meaningless without the VCF row
    if all(p in _NO_CALL for p in parts):
        return []
    if len(parts) != 2:
        return None
    if any(p in _NO_CALL for p in parts):
        return []
    return parts


def is_palindromic(ref: str, alt: str) -> bool:
    return len(ref) == len(alt) == 1 and COMPLEMENT.get(ref) == alt


def _resolve(genotype: str, ref: str, alt: str) -> tuple[str | None, str]:
    """Return (zygosity, detail). Detail is the strand used, or why it failed."""
    alleles = split_genotype(genotype)
    if alleles is None:
        return None, "genotype is not a readable two-allele call"
    if not alleles:
        return None, "no call"
    strand = "plus"
    if len(ref) != len(alt) and set(alleles) <= {"I", "D"}:
        longer, shorter = (alt, ref) if len(alt) > len(ref) else (ref, alt)
        alleles = [longer if a == "I" else shorter for a in alleles]
    if not set(alleles) <= {ref, alt}:
        flipped = ["".join(COMPLEMENT.get(b, "?") for b in reversed(a)) for a in alleles]
        if len(ref) == len(alt) == 1 and set(flipped) <= {ref, alt}:
            alleles, strand = flipped, "minus"
        else:
            return None, f"alleles {'/'.join(alleles)} do not match {ref}>{alt}"
    return {0: "ref", 1: "het", 2: "hom"}[alleles.count(alt)], strand


def call_zygosity(genotype: str, ref: str, alt: str) -> str | None:
    """Return 'ref' | 'het' | 'hom', or None if the genotype cannot be read as
    the ref/alt alleles on either strand."""
    zygosity, _ = _resolve(genotype, ref, alt)
    return zygosity


def classify(entry: dict, zygosity: str) -> tuple[str, str]:
    """Map a genotype at one panel locus to a category and a plain-language reason."""
    if zygosity == "ref":
        return "reference", "Tested; this variant is not carried."

    sig = (entry.get("clinvar_significance") or "").lower()
    inh = (entry.get("inheritance") or "").lower()
    sev = (entry.get("condition_severity") or "").lower()
    condition = entry.get("condition") or "the linked condition"
    note = entry.get(f"note_{zygosity}")
    is_uncertain = "uncertain" in sig or "conflicting" in sig
    is_pathogenic = "pathogenic" in sig and not is_uncertain
    is_benign = "benign" in sig and "pathogenic" not in sig

    if is_benign:
        return "benign", note or "Carried, but ClinVar classifies the allele benign; no action."

    if is_uncertain:
        if inh == "ar" and zygosity == "het" and sev in ("benign_trait", "low_penetrance"):
            why = ("a recessive trait usually considered harmless" if sev == "benign_trait"
                   else "a recessive condition that most people with the genotype never develop")
            return ("carrier", note or f"One copy of a variant linked to {condition}, {why}. "
                    "ClinVar submitters disagree about it. Not personally actionable.")
        text = "ClinVar submitters disagree or are uncertain about this variant. Not enough evidence to act on by itself."
        if "risk factor" in sig:
            text += " Some of them record it as a risk factor, so it is worth mentioning to a clinician alongside family history."
        return "uncertain", note or text

    if is_pathogenic:
        if inh in ("ar", "codominant"):
            if zygosity == "hom":
                return ("affected", note or
                        f"Two copies of a recessive pathogenic allele. This is the genotype seen in {condition}, "
                        "but it is not a diagnosis; confirm with a clinical assay.")
            return ("carrier", note or
                    f"One copy of a recessive pathogenic allele for {condition}. Matters for having children, "
                    "not usually for the carrier's own health.")
        if inh in ("ad", "risk_factor", "dominant"):
            return ("actionable", note or
                    f"One copy is enough to raise the risk of {condition}. "
                    "Confirm with a clinical assay before acting on it.")
        return ("actionable", note or "Pathogenic allele carried; inheritance not recorded. Clinical follow-up warranted.")

    return "uncertain", "Carried, but the panel has no usable ClinVar class for it."


def _flag_two_hits(findings: list[dict]) -> list[str]:
    """Mark genes with two different recessive variants, one copy each.

    If the two sit on opposite chromosomes both gene copies are changed, so "just a
    carrier" would be wrong. Genotypes without phase cannot tell.
    """
    by_gene: dict[str, list[dict]] = {}
    for f in findings:
        if f["category"] == "carrier" and f["zygosity"] == "het":
            by_gene.setdefault(f["gene"], []).append(f)
    flagged = sorted(g for g, hits in by_gene.items() if len(hits) > 1)
    for gene in flagged:
        names = " and ".join(h["hgvs_p"] or h["hgvs_c"] or h["id"] for h in by_gene[gene])
        for h in by_gene[gene]:
            h["possible_compound_het"] = True
            h["priority"] = CATEGORY_RANK["actionable"]
            h["rationale"] = (
                f"Possible compound heterozygote: carries {names} in {gene}, one copy of each. If they are on "
                f"opposite chromosomes, both copies of {gene} are changed ({h['condition']}). These data cannot "
                "tell; testing a parent or a phased clinical assay can."
            )
            if gene == "HFE":
                h["rationale"] += (
                    " For p.Cys282Tyr with p.His63Asp, 3.5% of men and 2.3% of women had been diagnosed with "
                    "haemochromatosis in one large US cohort (PMC4596892)."
                )
    return flagged


def screen(genotypes: dict[str, str], panel: list[dict], input_type: str | None = None) -> tuple[list[dict], dict]:
    """Screen genotypes against the panel and return (ranked findings, summary).

    input_type: "array", "sequencing" or None (unknown). Only "sequencing" turns off
    the warning about rare variants called on arrays.
    """
    counts = {c: 0 for c in CATEGORY_RANK}
    not_tested: list[dict] = []
    resolved: list[tuple[dict, str, str, str]] = []

    def skip(entry: dict, reason: str) -> None:
        not_tested.append({"id": entry["id"], "gene": entry["gene"], "variant": entry.get("hgvs_p") or entry.get("hgvs_c"),
                           "reason": reason})

    for entry in panel:
        geno = genotypes.get(entry["id"])
        if geno is None and entry.get("rsid"):
            geno = genotypes.get(entry["rsid"])
        if geno is None:
            skip(entry, "not in the input, or no call")
            continue
        zyg, detail = _resolve(geno, entry["ref_allele"], entry["alt_allele"])
        if zyg is None:
            skip(entry, detail)
        else:
            resolved.append((entry, str(geno).strip().upper(), zyg, detail))

    # A/T and C/G variants read the same on both strands, so the other loci must say
    # which strand this file uses.
    strands = {d for e, _, _, d in resolved
               if len(e["ref_allele"]) == len(e["alt_allele"]) == 1 and not is_palindromic(e["ref_allele"], e["alt_allele"])}
    findings: list[dict] = []
    for entry, geno, zyg, strand in resolved:
        palindromic = is_palindromic(entry["ref_allele"], entry["alt_allele"])
        # A heterozygote is the same on both strands; only homozygotes can be swapped.
        if palindromic and zyg != "het" and "minus" in strands:
            skip(entry, "strand unclear: other loci in this input are on the minus strand, and this "
                        f"{entry['ref_allele']}/{entry['alt_allele']} variant looks the same on both")
            continue
        category, rationale = classify(entry, zyg)
        notes = []
        if palindromic and zyg == "hom" and not strands:
            notes.append(f"Assumes the plus strand. This {entry['ref_allele']}/{entry['alt_allele']} variant looks the same on "
                         "both strands, and no other locus shows which one the input uses.")
        af = entry.get("gnomad_af")
        if (category in ("affected", "actionable", "carrier") and input_type != "sequencing"
                and (af is None or af < RARE_AF)):
            notes.append(ARRAY_NOTE)
        finding = {k: entry.get(k) for k in _FINDING_FIELDS}
        finding.update({
            "genotype": geno, "zygosity": zyg, "strand": strand, "category": category,
            "priority": CATEGORY_RANK[category], "rationale": rationale, "notes": notes,
            "possible_compound_het": False,
        })
        counts[category] += 1
        findings.append(finding)

    two_hit_genes = _flag_two_hits(findings)
    # Within a category, the rarer allele first; an unknown frequency counts as rare.
    findings.sort(key=lambda f: (f["priority"], f["gnomad_af"] or 0.0, f["gene"], f["id"]))

    summary = {
        "panels": sorted({p for e in panel for p in e.get("panels", [])}),
        "panel_size": len(panel),
        "loci_tested": len(findings),
        "loci_carried": len(findings) - counts["reference"],
        "reference": counts["reference"],
        "not_tested": len(not_tested),
        "not_tested_loci": not_tested,
        "actionable": counts["actionable"],
        "affected": counts["affected"],
        "carriers": counts["carrier"],
        "uncertain": counts["uncertain"],
        "benign": counts["benign"],
        "possible_compound_het_genes": two_hit_genes,
    }
    return findings, summary


def build_headline(summary: dict) -> str:
    tested, size = summary["loci_tested"], summary["panel_size"]
    if tested == 0:
        return (f"No result: none of the {size} catalogued panel loci could be read from this input. "
                "This is not a clear result.")
    acted, two_hits = summary["actionable"] + summary["affected"], summary.get("possible_compound_het_genes") or []
    leads = []
    if acted:
        leads.append("Actionable finding present")
    if two_hits:
        leads.append(f"Possible compound heterozygote in {', '.join(two_hits)}")
    if not leads:
        leads.append("No actionable pathogenic variant found at the loci tested")
    parts = []
    if acted:
        parts.append(f"{acted} actionable/affected")
    for key, word in (("carriers", "carrier"), ("uncertain", "uncertain"), ("benign", "benign")):
        if summary[key]:
            parts.append(f"{summary[key]} {word}")
    parts.append(f"{summary['reference']} not carried")
    text = f"{'; '.join(leads)}. {tested} of {size} panel loci tested: {', '.join(parts)}."
    if summary["not_tested"]:
        text += f" {summary['not_tested']} could not be tested."
    return text
