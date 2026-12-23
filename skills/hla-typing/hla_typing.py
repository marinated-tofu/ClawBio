#!/usr/bin/env python3
"""hla-typing - MHC variant triage and published HLA tag-SNP proxy calls from a VCF.

This script does NOT call HLA alleles. Allele-level (2-field) HLA typing needs
read-level evidence against the IPD-IMGT/HLA allele sequences; a VCF of variants
called against the primary GRCh38 path cannot support it. What this script does:

1. parses a chromosome 6 VCF/TSV and assigns each variant to a classical HLA gene
   using Ensembl gene windows for the declared build;
2. reports genotype coverage per gene, so a user can see whether a dedicated typer
   has anything to work with;
3. genotypes the one tag SNP whose proxy performance for a clinically actionable
   HLA allele is published and verifiable (rs2395029 for HLA-B*57:01), and reports
   it as a proxy with its published performance, never as a type;
4. refuses to report anything when the build looks wrong or the data are absent.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = SKILL_DIR.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.report import (  # noqa: E402
    Dataset,
    skill_version,
    write_result_json,
)
from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device and does not "
    "provide clinical diagnoses. Consult a healthcare professional before making any "
    "medical decisions."
)

REFERENCE_DIR = SKILL_DIR / "reference"
BUILDS = ("GRCh38", "GRCh37")
# Build aliases users and VCF headers actually write.
BUILD_ALIASES = {
    "grch38": "GRCh38", "hg38": "GRCh38", "b38": "GRCh38", "38": "GRCh38",
    "grch37": "GRCh37", "hg19": "GRCh37", "b37": "GRCh37", "37": "GRCh37",
}
# Sequence-based typers that do what this skill deliberately does not.
TYPERS = ("HLA*LA", "OptiType", "arcasHLA", "T1K")


@dataclass(frozen=True)
class GeneWindow:
    gene: str
    ensembl_gene_id: str
    build: str
    chrom: str
    start: int
    end: int
    strand: str


@dataclass(frozen=True)
class TagSnp:
    rsid: str
    gene: str
    tagged_allele: str
    build: str
    chrom: str
    pos: int
    ref: str
    tag_allele: str
    population: str
    sensitivity: float
    specificity: float
    ppv: float
    npv: float
    citation: str


@dataclass(frozen=True)
class Variant:
    chrom: str          # as written in the file
    contig: str         # normalised: "6" for chr6/6, else the original name
    pos: int
    rsid: str
    ref: str
    alts: tuple[str, ...]
    genotype: str
    line_number: int


# --------------------------------------------------------------------------
# Reference tables
# --------------------------------------------------------------------------

def _read_table(path: Path) -> list[dict[str, str]]:
    rows = [line for line in path.read_text(encoding="utf-8").splitlines() if not line.startswith("#")]
    return list(csv.DictReader(rows, delimiter="\t"))


def normalise_build(value: str) -> str:
    """Canonical build name, or raise ValueError. Accepts hg19/hg38/b37/b38."""
    key = str(value).strip().lower().replace("_", "").replace("-", "")
    if key in BUILD_ALIASES:
        return BUILD_ALIASES[key]
    raise ValueError(f"unknown genome build {value!r}; use one of {', '.join(BUILDS)}")


def load_gene_windows(build: str) -> list[GeneWindow]:
    """HLA gene windows for `build`, from reference/hla_gene_windows.tsv (Ensembl)."""
    build = normalise_build(build)
    return [
        GeneWindow(r["gene"], r["ensembl_gene_id"], r["build"], r["chrom"],
                   int(r["start"]), int(r["end"]), r["strand"])
        for r in _read_table(REFERENCE_DIR / "hla_gene_windows.tsv")
        if r["build"] == build
    ]


def load_tag_snps(build: str) -> dict[str, TagSnp]:
    """Tag SNPs for `build`, keyed by rsID, from reference/tag_snps.tsv."""
    build = normalise_build(build)
    out: dict[str, TagSnp] = {}
    for r in _read_table(REFERENCE_DIR / "tag_snps.tsv"):
        if r["build"] != build:
            continue
        out[r["rsid"]] = TagSnp(
            r["rsid"], r["gene"], r["tagged_allele"], r["build"], r["chrom"], int(r["pos"]),
            r["ref"], r["tag_allele"], r["population"], float(r["sensitivity"]),
            float(r["specificity"]), float(r["ppv"]), float(r["npv"]), r["citation"],
        )
    return out


def other_build(build: str) -> str:
    return "GRCh37" if normalise_build(build) == "GRCh38" else "GRCh38"


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

def normalise_contig(chrom: str) -> str:
    """'chr6' and '6' are the same primary contig. ALT/patch contigs keep their name."""
    name = chrom.strip()
    bare = name[3:] if name.lower().startswith("chr") else name
    if bare == "6" or bare.upper() == "6":
        return "6"
    return name


def allele_dosage(genotype: str, allele_index: int) -> int | None:
    """Copies of ALT number `allele_index` in a VCF GT field.

    VCFv4.3 section 1.6.2: GT is a '/'- or '|'-separated list of indices into
    [REF, *ALT]; '.' marks a missing allele. Any missing allele, or anything that
    is not an index, gives None - never a confident 0, because 'not called' and
    'reference' are different answers.
    """
    if genotype is None:
        return None
    field = str(genotype).strip().split(":")[0].replace("|", "/")
    if not field:
        return None
    parts = field.split("/")
    dosage = 0
    for part in parts:
        part = part.strip()
        if not part.isdigit():
            return None
        dosage += int(part) == allele_index
    return dosage


def assign_genes(chrom: str, pos: int, windows: list[GeneWindow]) -> list[str]:
    """Every gene whose window contains `pos`. ALT MHC contigs never match.

    HLA-DQA1 (6:32,628,179-32,659,533) and HLA-DQB1 (6:32,640,622-32,668,383) overlap on
    GRCh38, so a position can belong to two genes. Returning only the first match hides
    one of them, which is why this returns a list.
    """
    if normalise_contig(chrom) != "6":
        return []
    return [w.gene for w in windows if w.start <= pos <= w.end]


def assign_gene(chrom: str, pos: int, windows: list[GeneWindow]) -> str | None:
    """First gene whose window contains `pos`, or None. See assign_genes for overlaps."""
    genes = assign_genes(chrom, pos, windows)
    return genes[0] if genes else None


_HEADER_BUILD_HINTS = (("grch38", "GRCh38"), ("hg38", "GRCh38"), ("grch37", "GRCh37"), ("hg19", "GRCh37"))


def _header_build(header_lines: list[str]) -> tuple[str, str] | None:
    """(build, the header text that said so) from ##reference / ##assembly lines."""
    for line in header_lines:
        low = line.lower()
        if not (low.startswith("##reference") or "assembly" in low or low.startswith("##contig")):
            continue
        for needle, build in _HEADER_BUILD_HINTS:
            if needle in low:
                return build, line.strip()
    return None


def _parse_record(fields: list[str], line_number: int) -> Variant | None:
    """A VCF data line (>=10 columns) or a chrom/pos/ref/alt/genotype row."""
    if len(fields) >= 10:
        chrom, pos, rsid, ref, alt = fields[0], fields[1], fields[2], fields[3], fields[4]
        genotype = fields[9]
    elif len(fields) == 5:
        chrom, pos, ref, alt, genotype = fields
        rsid = "."
    else:
        return None
    if not pos.strip().isdigit():
        return None
    if not ref or not alt:
        return None
    return Variant(
        chrom=chrom.strip(),
        contig=normalise_contig(chrom),
        pos=int(pos),
        rsid=rsid.strip(),
        ref=ref.strip().upper(),
        alts=tuple(a.strip().upper() for a in alt.split(",") if a.strip()),
        genotype=genotype.strip(),
        line_number=line_number,
    )


def validate_input(input_path: Path, build: str = "GRCh38") -> dict:
    """Parse the input file. Returns {variants, skipped, header, source, build, checksum}.

    Exits non-zero when the file is missing: a typo in a path must not look like a
    sample with no HLA variants.
    """
    input_path = Path(input_path)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)
    build = normalise_build(build)

    variants: list[Variant] = []
    skipped: list[tuple[int, str]] = []
    header_lines: list[str] = []
    raw = input_path.read_bytes()
    for number, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            header_lines.append(stripped)
            continue
        fields = stripped.split("\t") if "\t" in stripped else stripped.split(",")
        record = _parse_record([f for f in fields], number)
        if record is None:
            skipped.append((number, stripped[:120]))
            continue
        variants.append(record)

    for number, text in skipped:
        print(f"Skipped line {number}: not a variant record: {text}", file=sys.stderr)
    if skipped:
        print(f"Skipped {len(skipped)} malformed record(s).", file=sys.stderr)

    return {
        "variants": variants,
        "skipped": skipped,
        "header": header_lines,
        "source": input_path.name,
        "build": build,
        "checksum": hashlib.sha256(raw).hexdigest(),
    }


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------

def _tag_call(tag: TagSnp, variants: list[Variant], build: str) -> dict:
    """Genotype one tag SNP. Status is one of:

    tag_positive / tag_negative  - called, at least one / no copy of the tag allele
    no_call                      - site present, genotype missing
    not_genotyped                - site absent from the file
    reference_mismatch           - site present but REF is not the expected base
    build_mismatch               - the rsID sits at the other build's coordinate
    """
    base = {
        "rsid": tag.rsid,
        "tagged_allele": tag.tagged_allele,
        "gene": tag.gene,
        "build": build,
        "position": f"{tag.chrom}:{tag.pos}",
        "expected_ref": tag.ref,
        "tag_allele": tag.tag_allele,
        "genotype": None,
        "dosage": None,
        "multiallelic": False,
        "status": "not_genotyped",
        "population": tag.population,
        "sensitivity": tag.sensitivity,
        "specificity": tag.specificity,
        "ppv": tag.ppv,
        "npv": tag.npv,
        "citation": tag.citation,
    }

    # The same rsID at the other build's position means the file is on that build.
    alt_pos = load_tag_snps(other_build(build)).get(tag.rsid)
    for v in variants:
        if v.contig == "6" and alt_pos and v.pos == alt_pos.pos and v.rsid == tag.rsid:
            base["status"] = "build_mismatch"
            base["genotype"] = v.genotype
            return base

    matches = [v for v in variants if v.contig == "6"
               and (v.pos == tag.pos or (v.rsid == tag.rsid and v.rsid != "."))]
    if not matches:
        return base

    variant = matches[0]
    base["genotype"] = variant.genotype
    base["multiallelic"] = len(variant.alts) > 1
    if variant.ref != tag.ref:
        base["status"] = "reference_mismatch"
        base["observed_ref"] = variant.ref
        return base
    if tag.tag_allele not in variant.alts:
        # The site is called and the tag allele is not among its ALTs.
        dosage = allele_dosage(variant.genotype, 1)
        base["dosage"] = None if dosage is None else 0
        base["status"] = "no_call" if dosage is None else "tag_negative"
        return base

    index = variant.alts.index(tag.tag_allele) + 1
    dosage = allele_dosage(variant.genotype, index)
    base["dosage"] = dosage
    if dosage is None:
        base["status"] = "no_call"
    elif dosage > 0:
        base["status"] = "tag_positive"
    else:
        base["status"] = "tag_negative"
    return base


def run_analysis(data: dict, build: str | None = None) -> dict:
    """Assign variants to HLA genes and genotype the bundled tag SNPs."""
    build = normalise_build(build or data.get("build", "GRCh38"))
    variants: list[Variant] = list(data.get("variants", []))
    windows = load_gene_windows(build)
    tags = load_tag_snps(build)

    warnings: list[str] = []
    header_build = _header_build(data.get("header", []))
    if header_build and header_build[0] != build:
        warnings.append(
            f"The file header says {header_build[0]} ({header_build[1]}) but the run was told "
            f"{build}. Gene windows differ between builds by ~30 kb, so locus assignment and "
            f"the tag-SNP position would both be wrong. Re-run with --build {header_build[0]}."
        )

    per_gene = {w.gene: {"gene": w.gene, "ensembl_gene_id": w.ensembl_gene_id,
                         "window": f"{w.chrom}:{w.start}-{w.end}", "variants": 0,
                         "heterozygous": 0, "homozygous_alt": 0, "no_call": 0}
                for w in windows}
    off_chr6 = 0
    chr6_outside_genes = 0
    in_gene_variants = 0
    overlapping = 0
    for v in variants:
        if v.contig != "6":
            off_chr6 += 1
            continue
        genes = assign_genes(v.chrom, v.pos, windows)
        if not genes:
            chr6_outside_genes += 1
            continue
        in_gene_variants += 1
        if len(genes) > 1:
            overlapping += 1
        dosage = allele_dosage(v.genotype, 1)
        for gene in genes:
            row = per_gene[gene]
            row["variants"] += 1
            if dosage is None:
                row["no_call"] += 1
            elif dosage == 1:
                row["heterozygous"] += 1
            elif dosage >= 2:
                row["homozygous_alt"] += 1

    tag_calls = [_tag_call(tag, variants, build) for tag in tags.values()]
    if any(call["status"] == "build_mismatch" for call in tag_calls):
        mismatched = next(c for c in tag_calls if c["status"] == "build_mismatch")
        warnings.append(
            f"{mismatched['rsid']} appears at the {other_build(build)} coordinate, so the file "
            f"looks like {other_build(build)} while the run was told {build}. No locus or proxy "
            f"call is reported. Re-run with --build {other_build(build)}."
        )

    parsed = len(variants)
    status = "abstained" if parsed == 0 or warnings else "ok"
    return {
        "skill": "hla-typing",
        "version": skill_version(__file__),
        "status": status,
        "summary": {
            "input_file": data.get("source", "unknown"),
            "build": build,
            "variants_parsed": parsed,
            "records_skipped": len(data.get("skipped", [])),
            "variants_in_hla_genes": in_gene_variants,
            "variants_in_overlapping_windows": overlapping,
            "variants_chr6_outside_hla_genes": chr6_outside_genes,
            "variants_off_chr6": off_chr6,
            "genes_with_variants": sum(1 for r in per_gene.values() if r["variants"]),
            "build_warning": "; ".join(warnings) if warnings else None,
            "allele_level_typing": False,
        },
        "data": {
            "loci": [per_gene[w.gene] for w in windows],
            "tag_snps": tag_calls,
            "skipped_records": [{"line": n, "text": t} for n, t in data.get("skipped", [])],
        },
        # Kept for backwards compatibility with the 0.1.x result.json consumers.
        "variants_processed": parsed,
        "source": data.get("source", "unknown"),
        "checksum": data.get("checksum", ""),
    }


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

_STATUS_TEXT = {
    "tag_positive": "tag-positive (proxy-positive carrier)",
    "tag_negative": "tag-negative",
    "no_call": "no call at the tag site",
    "not_genotyped": "site not in the input file",
    "reference_mismatch": "refused: REF base does not match the reference record",
    "build_mismatch": "refused: position belongs to the other genome build",
}


def _report_lines(result: dict) -> list[str]:
    s = result["summary"]
    tags = result["data"]["tag_snps"]
    lines = [
        "# HLA Typing Report",
        "",
        f"**Input**: {s['input_file']}",
        f"**Genome build**: {s['build']} (Ensembl gene windows)",
        f"**Variants parsed**: {s['variants_parsed']}",
        f"**Malformed records skipped**: {s['records_skipped']}",
        f"**Status**: {result['status']}",
        "",
        "> This skill does not call HLA alleles. A VCF of variants against the primary "
        "chromosome 6 path carries no read-level evidence against the IPD-IMGT/HLA allele "
        f"sequences, so no 2-field type (for example A\\*02:01) can be derived from it. For "
        f"allele-level typing use a sequence-based typer: {', '.join(TYPERS)}.",
        "",
    ]

    if s["build_warning"]:
        lines += ["## Build warning", "", f"**{s['build_warning']}**", ""]

    if s["variants_parsed"] == 0:
        lines += [
            "## Result",
            "",
            "**Abstained: the input contained no variants.** No locus coverage and no tag-SNP "
            "call can be reported from an empty file. Check that the file is a VCF or a "
            "chrom/pos/ref/alt/genotype table and that it covers chromosome 6.",
            "",
        ]
    else:
        lines += [
            "## Variant coverage by HLA gene",
            "",
            "| Gene | Ensembl ID | Window | Variants | Het | Hom ALT | No-call |",
            "|------|------------|--------|---------:|----:|--------:|--------:|",
        ]
        for row in result["data"]["loci"]:
            lines.append(
                f"| {row['gene']} | {row['ensembl_gene_id']} | {row['window']} | {row['variants']} "
                f"| {row['heterozygous']} | {row['homozygous_alt']} | {row['no_call']} |"
            )
        lines += [
            "",
            f"Variants counted in more than one gene: {s['variants_in_overlapping_windows']} "
            "(HLA-DQA1 and HLA-DQB1 overlap, so a variant there is counted under both; the "
            "per-gene rows therefore sum to more than the total).",
            "",
            f"Variants on chromosome 6 outside these windows: {s['variants_chr6_outside_hla_genes']}. "
            f"Variants on other contigs (including ALT MHC haplotypes): {s['variants_off_chr6']}.",
            "",
            "Coverage is a count of called sites, not a type. A gene with zero variants may be "
            "homozygous reference, untargeted by the capture kit, or unmappable against the "
            "primary path; these three cannot be told apart from a VCF.",
            "",
        ]

    lines += ["## Tag-SNP proxy calls", ""]
    for call in tags:
        lines += [
            f"### {call['rsid']} ({call['gene']}) - proxy for {call['tagged_allele']}",
            "",
            f"- **Result**: {_STATUS_TEXT[call['status']]}",
            f"- **Genotype**: {call['genotype'] or 'not available'}"
            + (f" (ALT copies of {call['tag_allele']}: {call['dosage']})" if call["dosage"] is not None else ""),
            f"- **Site**: {call['position']} {call['build']}, expected REF {call['expected_ref']}, "
            f"tag allele {call['tag_allele']}"
            + ("  — multi-allelic site; only the tag allele was counted" if call["multiallelic"] else ""),
            f"- **Published performance for {call['tagged_allele']} carriage**: sensitivity "
            f"{call['sensitivity'] * 100:.0f}%, specificity {call['specificity'] * 100:.0f}%, "
            f"PPV {call['ppv'] * 100:.0f}%, NPV {call['npv'] * 100:.0f}% in {call['population']}",
            f"- **Source**: {call['citation']}",
            "",
        ]
        if call["status"] == "tag_positive":
            lines += [
                f"A tag-positive result is not an HLA type. With PPV {call['ppv'] * 100:.0f}% in the "
                f"cited cohort, about 1 in 17 proxy-positive people do not carry "
                f"{call['tagged_allele']}. Confirmatory HLA typing is required before any "
                "prescribing decision.",
                "",
            ]
        elif call["status"] == "tag_negative":
            lines += [
                "A tag-negative result lowers but does not exclude carriage: the cited linkage "
                "disequilibrium is incomplete, and it was measured in a European-ancestry cohort. "
                "In other ancestries the proxy has not been validated here, so confirmatory typing "
                "is still the only way to exclude the allele.",
                "",
            ]
        elif call["status"] in ("no_call", "not_genotyped"):
            lines += [
                "No result: the site was not called in this file. This is not a negative result. "
                "Confirmatory typing, or a VCF that includes the site, is needed.",
                "",
            ]

    if result["data"]["skipped_records"]:
        lines += ["## Skipped records", "",
                  f"{len(result['data']['skipped_records'])} line(s) were not variant records "
                  "and were skipped (line numbers in result.json):", ""]
        for row in result["data"]["skipped_records"][:10]:
            lines.append(f"- line {row['line']}: `{row['text']}`")
        lines.append("")

    lines += [
        "## Interpretation",
        "",
        "- Use the coverage table to decide whether a sequence-based typer has data to work with, "
        "not to infer a genotype.",
        "- A tag-SNP proxy is actionable only as a trigger for confirmatory typing.",
        "- Any ancestry other than the cited cohort's invalidates the published predictive values, "
        "because they depend on local linkage disequilibrium and allele frequency.",
        "",
        f"*{DISCLAIMER}*",
        "",
    ]
    return lines


def write_report(result: dict, output_dir: Path) -> None:
    """Write report.md, result.json and tables/ to output_dir."""
    output_dir = Path(output_dir)
    (output_dir / "tables").mkdir(parents=True, exist_ok=True)

    (output_dir / "report.md").write_text("\n".join(_report_lines(result)), encoding="utf-8")

    loci = result["data"]["loci"]
    with open(output_dir / "tables" / "hla_loci.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(loci[0].keys()))
        writer.writeheader()
        writer.writerows(loci)

    tag_fields = ["rsid", "gene", "tagged_allele", "build", "position", "expected_ref",
                  "tag_allele", "genotype", "dosage", "multiallelic", "status", "population",
                  "sensitivity", "specificity", "ppv", "npv", "citation"]
    with open(output_dir / "tables" / "tag_snps.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=tag_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result["data"]["tag_snps"])

    write_result_json(
        output_dir,
        skill="hla-typing",
        version=result["version"],
        summary=result["summary"],
        data=result["data"],
        input_checksum=result.get("checksum", ""),
        datasets=[
            Dataset("https://rest.ensembl.org", "hla_gene_windows", "retrieved 2026-12-23"),
            Dataset("https://rest.ensembl.org", "variation/rs2395029", "retrieved 2026-12-23"),
            Dataset("https://doi.org/10.1086", "colombo-2008-hcp5-591184", "2008"),
        ],
        status=result["status"],
        ok=result["status"] == "ok",
    )

    print(f"Report written to {output_dir / 'report.md'}")
    print(f"Results written to {output_dir / 'result.json'}")


def write_repro_bundle(output_dir: Path, run_args: list) -> None:
    """Write reproducibility/ (commands.sh, environment.yml, checksums.sha256)."""
    output_dir = Path(output_dir)
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/hla-typing/hla_typing.py"),
            args=run_args,
            comment="Replay the hla-typing run that produced this bundle.",
        ),
        repo_root=_PROJECT_ROOT,
    )
    # The script uses only the standard library and clawbio.common.
    env = write_environment_yml(output_dir, "clawbio-hla-typing", pip_deps=[])
    write_checksums(
        [output_dir / "report.md", output_dir / "result.json",
         output_dir / "tables" / "hla_loci.csv", output_dir / "tables" / "tag_snps.csv", env],
        output_dir,
        anchor=output_dir,
    )


def run_demo(output_dir: Path, build: str = "GRCh38") -> list:
    demo_input = SKILL_DIR / "demo_input.txt"
    if not demo_input.exists():
        print("Error: demo data not found", file=sys.stderr)
        sys.exit(1)
    data = validate_input(demo_input, build=build)
    result = run_analysis(data, build=build)
    write_report(result, output_dir)
    return ["--demo", "--build", build, "--output", ReproPath(Path(output_dir), anchor="output_dir")]


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, dest="input_file", help="Input VCF or chrom/pos/ref/alt/genotype table")
    parser.add_argument("--output", type=Path, help="Output directory")
    parser.add_argument("--demo", action="store_true", help="Run with synthetic demo data")
    parser.add_argument("--build", default="GRCh38",
                        help="Genome build of the input: GRCh38 (default) or GRCh37")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        build = normalise_build(args.build)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.demo:
        output = (args.output or Path("/tmp") / "hla_typing" / "demo").resolve()
        run_args = run_demo(output, build=build)
    elif args.input_file:
        data = validate_input(args.input_file, build=build)
        result = run_analysis(data, build=build)
        output = (args.output or args.input_file.parent / "output").resolve()
        write_report(result, output)
        run_args = ["--input", ReproPath(Path(args.input_file).resolve()),
                    "--build", build,
                    "--output", ReproPath(output, anchor="output_dir")]
    else:
        print("Error: provide --input <file> or --demo", file=sys.stderr)
        return 1
    write_repro_bundle(output, run_args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
