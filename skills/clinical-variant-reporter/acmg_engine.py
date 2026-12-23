"""ACMG/AMP 2015 variant classification engine.

Implements the 28-criteria evidence framework (Richards et al., Genet Med 2015)
with combining rules for five-tier classification: Pathogenic, Likely Pathogenic,
VUS, Likely Benign, Benign.

References:
    Richards et al. (2015) PMID 25741868
    Abou Tayoun et al. (2018) PMID 30192042 (PVS1)
    Pejaver et al. (2022) PMID 36413997 (PP3/BP4 thresholds)
    Miller et al. (2023) PMC 10524344 (SF v3.2)
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

AcmgClass = Literal[
    "Pathogenic",
    "Likely Pathogenic",
    "Uncertain Significance",
    "Likely Benign",
    "Benign",
]

StrengthLevel = Literal[
    "stand_alone",
    "very_strong",
    "strong",
    "moderate",
    "supporting",
]

Direction = Literal["pathogenic", "benign"]

# ---------------------------------------------------------------------------
# ACMG SF v3.2 — 81 genes (Miller et al., Genet Med 2023, PMC 10524344; table at
# https://www.acmg.net/ACMG/UploadedPDFS/PDFDocuments/version-3-2-Secondary-Findings.aspx).
# CDH1 and EPCAM are NOT on the list; ACVRL1 and ENG are. v3.3 (2025) adds ABCD1,
# CYP27A1 and PLN, which are not screened here.
# ---------------------------------------------------------------------------
ACMG_SF_V32_GENES: frozenset[str] = frozenset({
    "ACTA2", "ACTC1", "ACVRL1", "APC", "APOB", "ATP7B", "BAG3", "BMPR1A",
    "BRCA1", "BRCA2", "BTD", "CACNA1S", "CALM1", "CALM2", "CALM3",
    "CASQ2", "COL3A1", "DES", "DSC2", "DSG2", "DSP",
    "ENG", "FBN1", "FLNC", "GAA", "GLA", "HFE", "HNF1A",
    "KCNH2", "KCNQ1", "LDLR", "LMNA", "MAX", "MEN1", "MLH1",
    "MSH2", "MSH6", "MUTYH", "MYBPC3", "MYH11", "MYH7", "MYL2",
    "MYL3", "NF2", "OTC", "PALB2", "PCSK9", "PKP2", "PMS2",
    "PRKAG2", "PTEN", "RB1", "RBM20", "RET", "RPE65", "RYR1",
    "RYR2", "SCN5A", "SDHAF2", "SDHB", "SDHC", "SDHD", "SMAD3",
    "SMAD4", "STK11", "TGFBR1", "TGFBR2", "TMEM127", "TMEM43",
    "TNNC1", "TNNI3", "TNNT2", "TP53", "TPM1", "TRDN", "TSC1",
    "TSC2", "TTN", "TTR", "VHL", "WT1",
})

# SF v3.2 table, column "Variants to report": these recessive genes are reportable only
# with two P/LP variants; HFE only for p.Cys282Tyr homozygotes; TTN only truncating.
ACMG_SF_BIALLELIC_GENES: frozenset[str] = frozenset({
    "MUTYH", "CASQ2", "TRDN", "BTD", "GAA", "RPE65", "ATP7B",
})

# BA1 exception list (Ghosh et al. 2018, PMC6188666, Table 1): common alleles that must not
# be called Benign on frequency alone. Matched by gene plus coding or protein change, so
# the check works on either assembly.
BA1_EXCEPTIONS: frozenset[tuple[str, str]] = frozenset({
    ("ACAD9", "c.-44_-41duptaag"), ("ACAD9", "c.-44_-41dup"),
    ("GJB2", "c.109g>a"), ("GJB2", "p.val37ile"),
    ("HFE", "c.187c>g"), ("HFE", "p.his63asp"),
    ("HFE", "c.845g>a"), ("HFE", "p.cys282tyr"),
    ("MEFV", "c.1105c>t"), ("MEFV", "p.pro369ser"),
    ("MEFV", "c.1223g>a"), ("MEFV", "p.arg408gln"),
    ("PIBF1", "c.1214g>a"), ("PIBF1", "p.arg405gln"),
    ("ACADS", "c.511c>t"), ("ACADS", "p.arg171trp"),
    ("BTD", "c.1330g>c"), ("BTD", "p.asp444his"),
})

# PVS1 needs a gene where loss of function causes the disease. No gene-mechanism database
# is consulted; only these are blocked. MYH7 and GFAP are the examples Richards et al. 2015
# name in the PVS1 caveats. PCSK9 loss of function lowers cholesterol; its disease variants
# are gain-of-function (MedlinePlus Genetics, PCSK9).
PVS1_NOT_LOF_MECHANISM: frozenset[str] = frozenset({"MYH7", "GFAP", "PCSK9"})

# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------
THRESHOLD_BA1_AF = 0.05          # Stand-alone benign (gnomAD AF > 5%)
THRESHOLD_BS1_AF = 0.01          # Strong benign (gnomAD AF > 1%)
THRESHOLD_PM2_AF_DEFAULT = 0.0001    # One cutoff for every gene: inheritance is not looked up
THRESHOLD_CADD_PATHOGENIC = 25.3     # PP3 supporting (Pejaver et al. 2022, Table 2)
THRESHOLD_CADD_BENIGN = 15.0         # BP4; stricter than Pejaver's 22.7
THRESHOLD_SPLICEAI_BENIGN = 0.1      # BP7: no predicted splice effect
CLINVAR_MIN_STARS = 2                # Minimum review stars for PP5/BP6 (and a PS1 comparator)

LOF_CONSEQUENCES: frozenset[str] = frozenset({
    "frameshift_variant",
    "stop_gained",
    "splice_donor_variant",
    "splice_acceptor_variant",
    "start_lost",
    "transcript_ablation",
})

MISSENSE_CONSEQUENCES: frozenset[str] = frozenset({
    "missense_variant",
})

SYNONYMOUS_CONSEQUENCES: frozenset[str] = frozenset({
    "synonymous_variant",
})

INFRAME_CONSEQUENCES: frozenset[str] = frozenset({
    "inframe_insertion",
    "inframe_deletion",
    "stop_lost",
})

# ---------------------------------------------------------------------------
# ClinVar clinical-significance vocabulary
# ---------------------------------------------------------------------------
# ClinVar significance reaches the engine in two shapes. VEP REST returns
# colocated_variants[].clin_sig as a JSON *list* of lower-case terms from the
# Ensembl clinical-significance enum, aggregated over every ClinVar record at
# the site. ClinVar's own strings are *scalars* that join several terms with
# "/" (compound, "Pathogenic/Likely_pathogenic"), "|" (VCF CLNSIG multi-value),
# ";" (variant_summary multi-value) or ", " (free text). Both shapes are
# reduced to one ordered tuple of normalised terms before any rule reads them,
# so no rule ever substring-matches a joined string: "benign, pathogenic"
# must never read as pathogenic support (issue #328).
CLINVAR_TERM_SEPARATORS = re.compile(r"[,;/|&]")

CLINVAR_PATHOGENIC_TERMS: frozenset[str] = frozenset({
    "pathogenic",
    "likely_pathogenic",
    "pathogenic_low_penetrance",
    "likely_pathogenic_low_penetrance",
})

CLINVAR_BENIGN_TERMS: frozenset[str] = frozenset({
    "benign",
    "likely_benign",
})

# Every spelling ClinVar and VEP have used for "submitters disagree". ClinVar
# renamed "interpretations" to "classifications" in 2024 and VEP caches of both
# vintages are in the wild, so both are kept deliberately. Anything else that
# starts with the same stem is treated the same way, so the next rename does
# not silently reopen the over-call this guards against.
CLINVAR_CONFLICTING_TERMS: frozenset[str] = frozenset({
    "conflicting_interpretations_of_pathogenicity",
    "conflicting_classifications_of_pathogenicity",
    "conflicting_data_from_submitters",
})
CLINVAR_CONFLICTING_STEM = "conflicting"


def normalize_clinvar_terms(significance: str | Sequence[str] | None) -> tuple[str, ...]:
    """Reduce a ClinVar significance value to an ordered tuple of unique terms.

    Accepts the scalar string form and the list (any sequence) form. Each chunk is
    split on every separator ClinVar or VEP use between terms, lower-cased,
    whitespace is collapsed to "_", and stray leading/trailing underscores
    (as in VEP's "pathogenic,_low_penetrance") are stripped. Order is kept and
    duplicates are dropped. None and empty values yield an empty tuple.

    Any other shape is a producer bug and raises rather than being coerced,
    because a silently empty tuple would read as "no ClinVar evidence".
    """
    if significance is None:
        chunks: list[str] = []
    elif isinstance(significance, str):
        chunks = [significance]
    elif isinstance(significance, Sequence) and not isinstance(significance, (bytes, bytearray)):
        chunks = [str(item) for item in significance if item is not None]
    else:
        raise TypeError(
            "ClinVar significance must be a string, a sequence of strings or None, "
            f"got {type(significance).__name__}"
        )

    terms: list[str] = []
    for chunk in chunks:
        for piece in CLINVAR_TERM_SEPARATORS.split(chunk):
            term = "_".join(piece.split()).lower().strip("_")
            if term and term not in terms:
                terms.append(term)
    return tuple(terms)


@dataclass(frozen=True)
class ClinVarAssertion:
    """A ClinVar significance value reduced to its evidential meaning.

    ``pathogenic_terms`` / ``benign_terms`` are the recognised directional
    terms present; ``conflicting_terms`` are the explicit "submitters
    disagree" tokens present. Every other term (uncertain significance, drug
    response, risk factor, not provided, a value from a future release, ...)
    is neutral: it neither supports nor blocks a direction.
    """
    terms: tuple[str, ...]
    pathogenic_terms: tuple[str, ...]
    benign_terms: tuple[str, ...]
    conflicting_terms: tuple[str, ...]

    @property
    def is_conflicting(self) -> bool:
        """True when ClinVar itself flags the record as conflicting, or when
        pathogenic-family and benign-family terms are both present. The
        second clause matters for VEP's aggregated list, which carries every
        ClinVar record at the site (all alleles) without a conflicting token."""
        return bool(self.conflicting_terms) or (bool(self.pathogenic_terms) and bool(self.benign_terms))

    @property
    def supports_pathogenic(self) -> bool:
        return bool(self.pathogenic_terms) and not self.is_conflicting

    @property
    def supports_benign(self) -> bool:
        return bool(self.benign_terms) and not self.is_conflicting

    @property
    def conflict_reason(self) -> str:
        """Human-readable explanation for report detail text; "" when clean."""
        if self.conflicting_terms:
            return "ClinVar flags this record as conflicting (" + ", ".join(self.conflicting_terms) + ")"
        if self.pathogenic_terms and self.benign_terms:
            return (
                "ClinVar assertions at this site conflict ("
                + ", ".join(self.pathogenic_terms + self.benign_terms) + ")"
            )
        return ""


def interpret_clinvar_significance(significance: str | Sequence[str] | None) -> ClinVarAssertion:
    """Parse a ClinVar significance value (either shape) into a ClinVarAssertion."""
    terms = normalize_clinvar_terms(significance)
    return ClinVarAssertion(
        terms=terms,
        pathogenic_terms=tuple(t for t in terms if t in CLINVAR_PATHOGENIC_TERMS),
        benign_terms=tuple(t for t in terms if t in CLINVAR_BENIGN_TERMS),
        conflicting_terms=tuple(
            t for t in terms
            if t in CLINVAR_CONFLICTING_TERMS or t.startswith(CLINVAR_CONFLICTING_STEM)
        ),
    )


def format_clinvar_significance(significance: str | Sequence[str] | None) -> str:
    """Display form for reports and tables: a scalar is passed through
    unchanged, a list is joined with "; " so no Python repr ever lands in a
    clinical artefact."""
    if significance is None:
        return ""
    if isinstance(significance, str):
        return significance
    return "; ".join(str(item) for item in significance if item is not None)


# SA stand-alone, VS very strong, S strong, M moderate, P supporting (one letter was ambiguous:
# stand_alone, strong and supporting all start with S)
STRENGTH_SHORT = {
    "stand_alone": "SA", "very_strong": "VS", "strong": "S", "moderate": "M", "supporting": "P",
}


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------
@dataclass
class EvidenceCriterion:
    """A single ACMG evidence criterion evaluation."""
    code: str
    triggered: bool
    strength: StrengthLevel
    direction: Direction
    source: str
    detail: str


@dataclass
class VariantEvidence:
    """Collected evidence for a single variant."""
    chrom: str
    pos: int
    ref: str
    alt: str
    rsid: str = ""
    gene: str = ""
    consequence: str = ""
    impact: str = ""
    hgvsc: str = ""
    hgvsp: str = ""
    transcript: str = ""

    # Either shape ClinVar data arrives in: a scalar string (demo cache,
    # ClinVar CLNSIG) or VEP REST's list of terms. Rules never read this
    # field directly; they go through ``clinvar_assertion``.
    clinvar_significance: str | Sequence[str] | None = ""
    clinvar_review_stars: int = 0
    # False when the source gave an assertion but no review status (VEP REST).
    clinvar_stars_known: bool = True
    # A DIFFERENT nucleotide change giving the same amino-acid change, already
    # established as pathogenic with >= 2 stars. Empty means PS1 is not assessed:
    # the variant's own ClinVar record is PP5 evidence, never PS1.
    ps1_comparator: str = ""

    gnomad_af: float | None = None
    gnomad_af_popmax: float | None = None
    # False when no frequency source was consulted, so None is not "absent".
    gnomad_queried: bool = True
    # "19/23" from VEP; used to spot truncations that escape NMD.
    exon: str = ""
    # False when the annotation source returned nothing for this variant.
    annotated: bool = True
    # Every rsID the annotation source lists for this allele.
    known_rsids: tuple[str, ...] = ()

    cadd_phred: float | None = None
    sift_prediction: str = ""
    polyphen_prediction: str = ""
    spliceai_max_delta: float | None = None

    is_lof: bool = False
    is_missense: bool = False
    is_synonymous: bool = False
    is_inframe_indel: bool = False

    @property
    def clinvar_assertion(self) -> ClinVarAssertion:
        """Structured reading of ``clinvar_significance`` for PS1/PP5/BP6."""
        return interpret_clinvar_significance(self.clinvar_significance)

    @property
    def clinvar_significance_text(self) -> str:
        """Display form of ``clinvar_significance`` for reports and tables."""
        return format_clinvar_significance(self.clinvar_significance)


@dataclass
class ClassifiedVariant:
    """A variant with its ACMG classification and evidence trail."""
    evidence: VariantEvidence
    criteria: list[EvidenceCriterion] = field(default_factory=list)
    classification: AcmgClass = "Uncertain Significance"
    is_secondary_finding: bool = False   # in an ACMG SF v3.2 gene; says nothing about reportability
    sf_reportable: bool = False          # meets the SF v3.2 "variants to report" rule
    sf_reason: str = ""
    genotype: str = ""                   # as in the VCF; "" for a sites-only VCF
    zygosity: str = ""                   # het, hom, hemi, not_carried, no_call or ""
    filt: str = ""

    @property
    def variant_key(self) -> str:
        return f"{self.evidence.chrom}:{self.evidence.pos}:{self.evidence.ref}:{self.evidence.alt}"

    @property
    def triggered_codes(self) -> list[str]:
        return [c.code for c in self.criteria if c.triggered]

    @property
    def evidence_summary(self) -> str:
        triggered = [c for c in self.criteria if c.triggered]
        if not triggered:
            return "No criteria triggered"
        return ", ".join(f"{c.code}({STRENGTH_SHORT[c.strength]})" for c in triggered)

    @property
    def clinvar_discordance(self) -> str:
        """Non-empty when ClinVar's own assertion points somewhere this automated call does not."""
        clinvar = self.evidence.clinvar_assertion
        if clinvar.is_conflicting:
            return ""
        if clinvar.supports_pathogenic and self.classification not in ("Pathogenic", "Likely Pathogenic"):
            return "ClinVar pathogenic, automated call lower"
        if clinvar.supports_benign and self.classification not in ("Benign", "Likely Benign"):
            return "ClinVar benign, automated call higher"
        return ""


# ---------------------------------------------------------------------------
# Criteria evaluation
# ---------------------------------------------------------------------------
def _is_ba1_exception(ev: VariantEvidence) -> bool:
    changes = (h.split(":")[-1].strip().lower() for h in (ev.hgvsc, ev.hgvsp) if h)
    return any((ev.gene, change) in BA1_EXCEPTIONS for change in changes)


def _eval_ba1(ev: VariantEvidence) -> EvidenceCriterion:
    """BA1: gnomAD AF > 5% → stand-alone benign, unless on the ClinGen exception list."""
    above = ev.gnomad_af is not None and ev.gnomad_af > THRESHOLD_BA1_AF
    if above and _is_ba1_exception(ev):
        return EvidenceCriterion(
            code="BA1", triggered=False, strength="stand_alone", direction="benign",
            source=f"gnomAD AF={ev.gnomad_af:.4f}",
            detail="AF > 5% but on the ClinGen BA1 exception list (Ghosh et al. 2018): "
                   "a common allele with established disease association",
        )
    triggered = above
    af_str = f"{ev.gnomad_af:.4f}" if ev.gnomad_af is not None else "N/A"
    return EvidenceCriterion(
        code="BA1",
        triggered=triggered,
        strength="stand_alone",
        direction="benign",
        source=f"gnomAD AF={af_str}",
        detail=f"Allele frequency {'>' if triggered else '<='} 5% in gnomAD"
        if ev.gnomad_af is not None else "gnomAD AF not available — BA1 not assessed",
    )


def _eval_bs1(ev: VariantEvidence) -> EvidenceCriterion:
    """BS1: gnomAD AF > 1% → strong benign."""
    triggered = ev.gnomad_af is not None and ev.gnomad_af > THRESHOLD_BS1_AF
    af_str = f"{ev.gnomad_af:.4f}" if ev.gnomad_af is not None else "N/A"
    return EvidenceCriterion(
        code="BS1",
        triggered=triggered,
        strength="strong",
        direction="benign",
        source=f"gnomAD AF={af_str}",
        detail=f"Allele frequency {'>' if triggered else '<='} 1% in gnomAD"
        if ev.gnomad_af is not None else "gnomAD AF not available — BS1 not assessed",
    )


def _eval_pm2(ev: VariantEvidence) -> EvidenceCriterion:
    """PM2: Absent or extremely rare in gnomAD."""
    threshold = THRESHOLD_PM2_AF_DEFAULT
    if ev.gnomad_af is None:
        return EvidenceCriterion(
            code="PM2",
            triggered=ev.gnomad_queried,
            strength="moderate",
            direction="pathogenic",
            source="gnomAD AF=absent" if ev.gnomad_queried else "gnomAD not consulted",
            detail="No gnomAD frequency listed for this allele, read as absent; confirm that gnomAD covers the site"
            if ev.gnomad_queried else "PM2 not assessed: no frequency source answered for this variant",
        )
    # Common in one population is not rare, whatever the global average says.
    highest = max(ev.gnomad_af, ev.gnomad_af_popmax or 0.0)
    triggered = highest < threshold
    popmax = f", popmax={ev.gnomad_af_popmax:.6f}" if ev.gnomad_af_popmax is not None else ""
    return EvidenceCriterion(
        code="PM2",
        triggered=triggered,
        strength="moderate",
        direction="pathogenic",
        source=f"gnomAD AF={ev.gnomad_af:.6f}{popmax}",
        detail=f"Highest allele frequency {'<' if triggered else '>='} {threshold} in gnomAD",
    )


def _in_last_exon(exon: str) -> bool:
    number, _, total = exon.partition("/")
    return bool(total) and number.split("-")[-1] == total


def _eval_pvs1(ev: VariantEvidence) -> EvidenceCriterion:
    """PVS1: null variant, at the strength the ClinGen SVI flowchart allows for its position.

    Abou Tayoun et al. 2018 (PMC6185798): a truncation in the last exon escapes
    nonsense-mediated decay, and an initiation-codon change is never full PVS1. Both are
    capped at moderate. Whether the gene causes disease by loss of function is not looked up.
    """
    is_null = ev.is_lof or ev.consequence in LOF_CONSEQUENCES
    strength: StrengthLevel = "very_strong"
    if not is_null:
        detail = f"Not a LoF variant type (consequence={ev.consequence})"
    elif ev.gene in PVS1_NOT_LOF_MECHANISM:
        detail = f"Withheld: loss of function is not the disease mechanism in {ev.gene}"
    elif ev.consequence == "start_lost":
        strength = "moderate"
        detail = "Initiation-codon change, capped at moderate (Abou Tayoun et al. 2018)"
    elif ev.consequence in ("stop_gained", "frameshift_variant") and _in_last_exon(ev.exon):
        strength = "moderate"
        detail = (f"Truncation in the last exon ({ev.exon}) escapes NMD, capped at moderate; raise to "
                  "strong by hand if more than 10% of the protein is lost (Abou Tayoun et al. 2018)")
    else:
        detail = ("Predicted loss-of-function variant. Not checked: whether loss of function is a "
                  f"disease mechanism for {ev.gene or 'this gene'}; confirm before relying on PVS1")
    return EvidenceCriterion(
        code="PVS1",
        triggered=is_null and ev.gene not in PVS1_NOT_LOF_MECHANISM,
        strength=strength,
        direction="pathogenic",
        source=f"consequence={ev.consequence}" + (f", exon={ev.exon}" if ev.exon else ""),
        detail=detail,
    )


def _clinvar_source(ev: VariantEvidence) -> str:
    stars = ev.clinvar_review_stars if ev.clinvar_stars_known else "not supplied"
    return f"ClinVar={ev.clinvar_significance_text}, stars={stars}"


def _withheld_detail(code: str, clinvar: ClinVarAssertion, otherwise: str) -> str:
    """Detail text for a ClinVar-backed rule that did not fire: name the
    conflict when that is the reason, so the audit trail says why."""
    if clinvar.is_conflicting:
        return f"{code} withheld — {clinvar.conflict_reason}"
    return otherwise


def _eval_ps1(ev: VariantEvidence) -> EvidenceCriterion:
    """PS1: same amino-acid change as an established pathogenic variant, by another nucleotide change.

    Richards et al. 2015, Table 3 example: "Val->Leu caused by either G>C or G>T in the same
    codon". The variant's own ClinVar record is not that evidence; counting it here as well as
    in PP5 would score one assertion twice.
    """
    clinvar = ev.clinvar_assertion
    triggered = ev.is_missense and bool(ev.ps1_comparator) and not clinvar.is_conflicting
    return EvidenceCriterion(
        code="PS1",
        triggered=triggered,
        strength="strong",
        direction="pathogenic",
        source=f"comparator={ev.ps1_comparator}" if ev.ps1_comparator else "no comparator variant supplied",
        detail="Same amino acid change as a different, established pathogenic nucleotide change"
        if triggered else _withheld_detail(
            "PS1", clinvar,
            "PS1 not assessed: needs a different nucleotide change with the same amino acid result",
        ),
    )


def _eval_pm1(ev: VariantEvidence) -> EvidenceCriterion:
    """PM1: mutational hot spot or critical domain. No hot-spot or domain source is consulted.

    VEP's impact tier is not a substitute: it is MODERATE for every missense variant.
    """
    return EvidenceCriterion(
        code="PM1",
        triggered=False,
        strength="moderate",
        direction="pathogenic",
        source="no hot-spot or domain data",
        detail="PM1 not assessed: needs curated hot-spot or functional-domain data for the gene",
    )


def _eval_pm4(ev: VariantEvidence) -> EvidenceCriterion:
    """PM4: Protein length change from in-frame indel or stop-loss."""
    triggered = ev.is_inframe_indel or ev.consequence in INFRAME_CONSEQUENCES
    return EvidenceCriterion(
        code="PM4",
        triggered=triggered,
        strength="moderate",
        direction="pathogenic",
        source=f"consequence={ev.consequence}",
        detail="In-frame insertion/deletion or stop-loss causing protein length change"
        if triggered else "Not an in-frame length-changing variant",
    )


def _in_silico_verdict(ev: VariantEvidence) -> tuple[str, str]:
    """One verdict ('damaging', 'benign' or '') plus its sources, shared by PP3 and BP4.

    CADD decides alone when it is available: ClinGen SVI recommends one calibrated tool
    chosen in advance (Pejaver et al. 2022). Otherwise SIFT and PolyPhen must both be
    present and agree, because PP3 and BP4 ask for multiple lines of evidence.
    """
    if ev.cadd_phred is not None:
        if ev.cadd_phred >= THRESHOLD_CADD_PATHOGENIC:
            return "damaging", f"CADD={ev.cadd_phred:.1f}≥{THRESHOLD_CADD_PATHOGENIC}"
        if ev.cadd_phred < THRESHOLD_CADD_BENIGN:
            return "benign", f"CADD={ev.cadd_phred:.1f}<{THRESHOLD_CADD_BENIGN}"
        return "", f"CADD={ev.cadd_phred:.1f} (indeterminate)"
    sift, polyphen = ev.sift_prediction.lower(), ev.polyphen_prediction.lower()
    source = "; ".join(f"{name}={value}" for name, value in
                       (("SIFT", ev.sift_prediction), ("PolyPhen", ev.polyphen_prediction)) if value)
    if sift.startswith("deleterious") and polyphen in ("probably_damaging", "possibly_damaging"):
        return "damaging", source
    if sift.startswith("tolerated") and polyphen == "benign":
        return "benign", source
    return "", source or "No in silico data available"


def _eval_pp3(ev: VariantEvidence) -> EvidenceCriterion:
    """PP3: computational evidence supports a deleterious effect (missense only)."""
    verdict, source = _in_silico_verdict(ev)
    triggered = verdict == "damaging" and ev.is_missense
    return EvidenceCriterion(
        code="PP3",
        triggered=triggered,
        strength="supporting",
        direction="pathogenic",
        source=source,
        detail="In silico evidence supports a deleterious effect"
        if triggered else "In silico evidence is absent, indeterminate, split or benign, or this is not a missense variant",
    )


def _eval_pp5(ev: VariantEvidence) -> EvidenceCriterion:
    """PP5: Reputable source reports variant as pathogenic."""
    clinvar = ev.clinvar_assertion
    triggered = clinvar.supports_pathogenic and ev.clinvar_review_stars >= CLINVAR_MIN_STARS
    return EvidenceCriterion(
        code="PP5",
        triggered=triggered,
        strength="supporting",
        direction="pathogenic",
        source=_clinvar_source(ev),
        detail="ClinVar reports Pathogenic/Likely Pathogenic with ≥2 review stars"
        if triggered else _withheld_detail(
            "PP5", clinvar, "ClinVar does not report pathogenic with sufficient review status",
        ),
    )


def _eval_bp4(ev: VariantEvidence) -> EvidenceCriterion:
    """BP4: computational evidence suggests no impact."""
    verdict, source = _in_silico_verdict(ev)
    triggered = verdict == "benign"
    return EvidenceCriterion(
        code="BP4",
        triggered=triggered,
        strength="supporting",
        direction="benign",
        source=source,
        detail="In silico evidence suggests no damaging effect"
        if triggered else "In silico evidence does not support a benign classification",
    )


def _eval_bp6(ev: VariantEvidence) -> EvidenceCriterion:
    """BP6: Reputable source reports variant as benign."""
    clinvar = ev.clinvar_assertion
    triggered = clinvar.supports_benign and ev.clinvar_review_stars >= CLINVAR_MIN_STARS
    return EvidenceCriterion(
        code="BP6",
        triggered=triggered,
        strength="supporting",
        direction="benign",
        source=_clinvar_source(ev),
        detail="ClinVar reports Benign/Likely Benign with ≥2 review stars"
        if triggered else _withheld_detail(
            "BP6", clinvar, "ClinVar does not report benign with sufficient review status",
        ),
    )


def _eval_bp7(ev: VariantEvidence) -> EvidenceCriterion:
    """BP7: Synonymous variant with no predicted splice impact."""
    is_syn = ev.is_synonymous or ev.consequence in SYNONYMOUS_CONSEQUENCES
    # BP7 requires a splice prediction showing no impact; a missing score is not one.
    no_splice_impact = ev.spliceai_max_delta is not None and ev.spliceai_max_delta < THRESHOLD_SPLICEAI_BENIGN
    triggered = is_syn and no_splice_impact
    return EvidenceCriterion(
        code="BP7",
        triggered=triggered,
        strength="supporting",
        direction="benign",
        source=f"consequence={ev.consequence}, SpliceAI={'N/A' if ev.spliceai_max_delta is None else ev.spliceai_max_delta}",
        detail="Synonymous variant with no predicted splice impact"
        if triggered else "Not a synonymous variant, splice impact predicted, or no SpliceAI score",
    )


def evaluate_criteria(ev: VariantEvidence) -> list[EvidenceCriterion]:
    """Evaluate all automatable ACMG/AMP criteria for a variant."""
    return [
        _eval_ba1(ev),
        _eval_bs1(ev),
        _eval_pm2(ev),
        _eval_pvs1(ev),
        _eval_ps1(ev),
        _eval_pm1(ev),
        _eval_pm4(ev),
        _eval_pp3(ev),
        _eval_pp5(ev),
        _eval_bp4(ev),
        _eval_bp6(ev),
        _eval_bp7(ev),
    ]


# ---------------------------------------------------------------------------
# Combining rules (Richards et al. 2015, Table 5)
# ---------------------------------------------------------------------------
def classify(criteria: list[EvidenceCriterion]) -> AcmgClass:
    """Apply ACMG/AMP combining rules to assign a five-tier classification."""
    pathogenic = [c for c in criteria if c.triggered and c.direction == "pathogenic"]
    benign = [c for c in criteria if c.triggered and c.direction == "benign"]

    pvs = sum(1 for c in pathogenic if c.strength == "very_strong")
    ps = sum(1 for c in pathogenic if c.strength == "strong")
    pm = sum(1 for c in pathogenic if c.strength == "moderate")
    pp = sum(1 for c in pathogenic if c.strength == "supporting")

    ba = sum(1 for c in benign if c.strength == "stand_alone")
    bs = sum(1 for c in benign if c.strength == "strong")
    bp = sum(1 for c in benign if c.strength == "supporting")

    # BA1 overrides everything
    if ba >= 1:
        return "Benign"

    # Benign
    if bs >= 2:
        return "Benign"

    # Conflicting evidence → VUS
    if pathogenic and benign:
        return "Uncertain Significance"

    # Pathogenic
    if any([
        pvs >= 1 and ps >= 1,
        pvs >= 1 and pm >= 2,
        pvs >= 1 and pm >= 1 and pp >= 1,
        pvs >= 1 and pp >= 2,
        ps >= 2,
        ps >= 1 and pm >= 3,
        ps >= 1 and pm >= 2 and pp >= 2,
        ps >= 1 and pm >= 1 and pp >= 4,
    ]):
        return "Pathogenic"

    # Likely Pathogenic
    if any([
        pvs >= 1 and pm >= 1,
        ps >= 1 and pm >= 1,
        ps >= 1 and pp >= 2,
        pm >= 3,
        pm >= 2 and pp >= 2,
        pm >= 1 and pp >= 4,
    ]):
        return "Likely Pathogenic"

    # Likely Benign
    if any([
        bs >= 1 and bp >= 1,
        bp >= 2,
    ]):
        return "Likely Benign"

    return "Uncertain Significance"


# ---------------------------------------------------------------------------
# High-level classification
# ---------------------------------------------------------------------------
def classify_variant(ev: VariantEvidence) -> ClassifiedVariant:
    """Evaluate all criteria and classify a single variant."""
    criteria = evaluate_criteria(ev)
    acmg_class = classify(criteria)
    is_sf = ev.gene in ACMG_SF_V32_GENES

    return ClassifiedVariant(
        evidence=ev,
        criteria=criteria,
        classification=acmg_class,
        is_secondary_finding=is_sf,
    )


def is_secondary_finding_gene(gene: str) -> bool:
    """Check whether a gene is on the ACMG SF v3.2 list."""
    return gene in ACMG_SF_V32_GENES


def assign_sf_reportability(classified: list[ClassifiedVariant]) -> None:
    """Apply the SF v3.2 "variants to report" column to a finished set of calls, in place.

    Works on the whole set because recessive genes need two P/LP variants. Two
    heterozygous variants in one gene count, but phase is unknown, so the reason says so.
    """
    def is_plp(cv: ClassifiedVariant) -> bool:
        return cv.classification in ("Pathogenic", "Likely Pathogenic")

    plp_per_gene: dict[str, int] = {}
    for cv in classified:
        if is_plp(cv):
            plp_per_gene[cv.evidence.gene] = plp_per_gene.get(cv.evidence.gene, 0) + 1

    for cv in classified:
        gene = cv.evidence.gene
        cv.sf_reportable, cv.sf_reason = False, ""
        if not cv.is_secondary_finding:
            continue
        if gene == "HFE":
            is_c282y = any((gene, h.split(":")[-1].lower()) in {("HFE", "c.845g>a"), ("HFE", "p.cys282tyr")}
                           for h in (cv.evidence.hgvsc, cv.evidence.hgvsp) if h)
            # The list names this genotype itself, so the automated call does not gate it.
            cv.sf_reportable = is_c282y and cv.zygosity == "hom" and cv.classification in (
                "Pathogenic", "Likely Pathogenic", "Uncertain Significance")
            cv.sf_reason = ("p.Cys282Tyr homozygote" if cv.sf_reportable
                            else "HFE is reported for p.Cys282Tyr homozygotes only")
        elif not is_plp(cv):
            cv.sf_reason = f"not P/LP ({cv.classification})"
        elif gene in ACMG_SF_BIALLELIC_GENES:
            if cv.zygosity == "hom":
                cv.sf_reportable, cv.sf_reason = True, "homozygous P/LP in a recessive gene"
            elif plp_per_gene[gene] >= 2:
                cv.sf_reportable, cv.sf_reason = True, "two P/LP variants in a recessive gene; confirm they are in trans"
            else:
                cv.sf_reason = "recessive gene: one P/LP variant is carrier status, not a secondary finding"
        elif gene == "TTN" and not (cv.evidence.is_lof or cv.evidence.consequence in LOF_CONSEQUENCES):
            cv.sf_reason = "only truncating TTN variants are reported"
        else:
            cv.sf_reportable, cv.sf_reason = True, "P/LP"
