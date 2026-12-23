"""
score_variants.py — Compute per-nutrient risk scores from SNP calls
Each SNP contributes a weighted score; composite scores are 0–10.

The arithmetic is exact. Weights are whole hundredths and a raw SNP score is
0, 0.5 or 1, so the weighted sum is a rational number; it is accumulated as a
Fraction and rounded half up at the end. Accumulating it in binary floating
point made the last published digit depend on the order of the rows in the
panel: the same genotypes scored 8.13 or 8.12 for vitamin D depending on where
rs4588 sat in the file.

A domain whose untested SNPs could still change its category is reported
Indeterminate rather than given one. The category is decided by scoring the
domain twice over its full weight — every untested SNP at 0 copies, then every
untested SNP at 2 copies — and seeing whether the two agree. A patient typed at
one of four omega-3 SNPs used to be reported 10.0/10 Elevated, the same number
as a patient homozygous for the risk allele at all four.
"""

import math
from collections import defaultdict
from fractions import Fraction

# Category thresholds on the 0–10 scale, as documented in SKILL.md:
# 0–3 Low, 3–6 Moderate, 6–10 Elevated.
LOW_MAX = Fraction(7, 2)
MODERATE_MAX = Fraction(13, 2)

CATEGORIES = ("Low", "Moderate", "Elevated", "Indeterminate", "Unknown")


def snp_raw_score(risk_count: int, inheritance: str = "additive") -> float:
    """
    Convert risk allele count to a 0–1 score.

    additive: 0 / 0.5 / 1.0 by copy number.
    dominant_protective: any non-risk copy is protective (0.0 unless
    homozygous for the risk allele). Used for lactase persistence at
    rs4988235, where -13910T is dominant.
    """
    if risk_count is None:
        return None
    if risk_count not in (0, 1, 2):
        raise ValueError(
            f"Unexpected risk_count={risk_count!r}. "
            f"Expected 0, 1, 2, or None."
        )
    if inheritance == "dominant_protective":
        return 1.0 if risk_count == 2 else 0.0
    if inheritance not in ("additive", "", None):
        raise ValueError(
            f"Unexpected inheritance={inheritance!r}. "
            f"Expected 'additive' or 'dominant_protective'."
        )
    return {0: 0.0, 1: 0.5, 2: 1.0}[risk_count]


def validate_panel(snp_panel: list) -> None:
    """
    Refuse a panel that cannot be scored, naming the entry at fault.

    A weight that is NaN fails every `> 0` comparison, so a domain with a NaN
    weight fell through to a flat score of 0.0 and was reported 'Low' — a
    patient homozygous for MTHFR 677T included. An infinite weight produced a
    score of NaN, which compares False against both thresholds and landed on
    'Elevated', and serialised as the invalid JSON token NaN. json.load accepts
    the NaN and Infinity literals, so a --panel file can carry either.
    """
    for i, snp in enumerate(snp_panel):
        rsid = snp.get("rsid") or f"entry {i}"
        for field in ("rsid", "gene", "nutrient_domain", "risk_allele", "ref_allele"):
            if not snp.get(field):
                raise ValueError(f"SNP panel entry {rsid}: missing required field '{field}'")
        for field in ("risk_allele", "ref_allele"):
            if snp[field] not in ("A", "C", "G", "T"):
                raise ValueError(
                    f"SNP panel entry {rsid}: {field} is {snp[field]!r}, expected a single "
                    f"base (A, C, G or T)"
                )
        if snp["ref_allele"] == snp["risk_allele"]:
            # Both strand readings would collapse to one base, so every call the
            # site could make would come back homozygous risk.
            raise ValueError(
                f"SNP panel entry {rsid}: ref_allele and risk_allele are both "
                f"{snp['risk_allele']!r}; a site needs two different alleles"
            )
        weight = snp.get("weight", 0.5)
        if not isinstance(weight, (int, float)) or isinstance(weight, bool):
            raise ValueError(f"SNP panel entry {rsid}: weight is {weight!r}, expected a number")
        if not math.isfinite(weight) or weight <= 0:
            raise ValueError(
                f"SNP panel entry {rsid}: weight is {weight!r}, expected a finite "
                f"positive number"
            )
        inheritance = snp.get("inheritance", "additive")
        if inheritance not in ("additive", "dominant_protective", "", None):
            raise ValueError(
                f"SNP panel entry {rsid}: inheritance is {inheritance!r}, expected "
                f"'additive' or 'dominant_protective'"
            )


def _round_half_up(value: Fraction, places: int = 2) -> float:
    """Round an exact value to `places` decimals, halves away from zero."""
    scale = 10 ** places
    scaled = value * scale
    whole = scaled.numerator // scaled.denominator
    if scaled - whole >= Fraction(1, 2):
        whole += 1
    return whole / scale


def _category(score: Fraction) -> str:
    """The category of an exact 0–10 score."""
    if score < LOW_MAX:
        return "Low"
    if score < MODERATE_MAX:
        return "Moderate"
    return "Elevated"


def compute_nutrient_risk_scores(snp_calls: dict, snp_panel: list) -> dict:
    """
    Returns a dict of nutrient_domain → {
        'score': float (0–10) | None,
        'category': str ('Low' | 'Moderate' | 'Elevated' | 'Indeterminate' | 'Unknown'),
        'score_range': [float, float] | None,
        'contributing_snps': list,
        'tested_snps': int,
        'missing_snps': int,
        'coverage': str,
    }

    'score' is the score of the SNPs that were called, renormalised over their
    weight. 'score_range' is what the domain could be once the untested SNPs
    are genotyped: the same weighted sum over the domain's full weight, with
    every untested SNP first at 0 copies and then at 2. With full coverage the
    two ends meet and the category is the score's own; otherwise the category
    is reported only when both ends agree on it, and is 'Indeterminate' when
    they do not.
    """
    validate_panel(snp_panel)

    # Index panel by rsid
    panel_index = {s["rsid"]: s for s in snp_panel}

    # Group by nutrient domain
    domain_snps = defaultdict(list)
    for snp in snp_panel:
        domain_snps[snp["nutrient_domain"]].append(snp["rsid"])

    results = {}

    for domain, rsids in domain_snps.items():
        weighted_sum = Fraction(0)
        max_possible = Fraction(0)
        domain_weight = Fraction(0)
        untested_weight = Fraction(0)
        contributing = []
        tested = 0
        missing = 0

        for rsid in rsids:
            call = snp_calls.get(rsid)
            panel_entry = panel_index[rsid]
            weight = panel_entry.get("weight", 0.5)
            exact_weight = Fraction(str(weight))
            domain_weight += exact_weight

            raw = None
            if call is not None and call["status"] in ("found",):
                raw = snp_raw_score(
                    call["risk_count"],
                    inheritance=panel_entry.get("inheritance", "additive"),
                )

            if raw is None:
                missing += 1
                untested_weight += exact_weight
                continue

            tested += 1
            weighted_sum += Fraction(raw) * exact_weight
            max_possible += exact_weight
            contributing.append({
                "rsid": rsid,
                "gene": panel_entry["gene"],
                "genotype": call["normalised"],
                "risk_count": call["risk_count"],
                "raw_score": raw,
                "weight": weight,
                "effect_direction": panel_entry.get("effect_direction", ""),
            })

        # Normalise to 0–10; handle all-missing. validate_panel guarantees every
        # weight is finite and positive, so max_possible > 0 exactly when a SNP
        # of this domain was called.
        if tested == 0:
            score = None
            exact = None
            category = "Unknown"
            score_range = None
        else:
            exact = weighted_sum / max_possible * 10
            score = _round_half_up(exact)
            # What the domain could be once the untested SNPs are typed: the
            # same evidence over the domain's full weight, with the untested
            # SNPs contributing nothing and then contributing everything.
            lowest = weighted_sum / domain_weight * 10
            highest = (weighted_sum + untested_weight) / domain_weight * 10
            score_range = [_round_half_up(lowest), _round_half_up(highest)]
            if _category(lowest) == _category(highest):
                # Either full coverage, or the untested SNPs cannot change the
                # answer. Both ends agree, and the score lies between them.
                category = _category(exact)
            else:
                category = "Indeterminate"

        total_in_domain = tested + missing
        coverage_str = f"{tested}/{total_in_domain} SNPs tested"

        results[domain] = {
            "score": score,
            "category": category,
            "score_range": score_range,
            "contributing_snps": contributing,
            "tested_snps": tested,
            "missing_snps": missing,
            "coverage": coverage_str,
        }

    return results
