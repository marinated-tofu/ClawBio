#!/usr/bin/env python3
"""Command line for clinical-variant-prioritizer.

    python skills/clinical-variant-prioritizer/clinical_variant_prioritizer.py --input genome.txt --output out
    python skills/clinical-variant-prioritizer/clinical_variant_prioritizer.py --demo --output /tmp/cvp_demo
"""
from __future__ import annotations

import argparse
import csv
import re
import shlex
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
for folder in (SKILL_DIR, SKILL_DIR.parents[1]):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from api import _DEFAULT_PANEL, VERSION, run  # noqa: E402
from clawbio.common.checksums import sha256_file  # noqa: E402
from clawbio.common.parsers import detect_format, open_genetic_file, parse_genetic_file  # noqa: E402
from clawbio.common.report import write_result_json  # noqa: E402
from clawbio.common.reproducibility import write_checksums, write_commands_sh, write_environment_yml  # noqa: E402

DEMO_INPUT = SKILL_DIR / "example_data" / "demo_genotypes.txt"
COLUMNS = ("gene", "hgvs_p", "hgvs_c", "id", "genotype", "zygosity", "category", "possible_compound_het",
           "clinvar_significance", "clinvar_review", "gnomad_af", "condition", "inheritance", "rationale")


def read_genotypes(path: Path, fmt: str = "auto") -> tuple[dict[str, str], str, list[str]]:
    """Return ({rsid: "allele/allele"}, format, warnings). Raises ValueError on an unusable file."""
    fmt = detect_format(path) if fmt == "auto" else fmt
    records = parse_genetic_file(path, fmt)
    failed = _vcf_failed_ids(path) if fmt == "vcf" else set()
    genotypes: dict[str, str] = {}
    for key, rec in records.items():
        if key in failed:
            continue
        value = f"{rec.allele1}/{rec.allele2}" if rec.allele1 and rec.allele2 else rec.genotype
        for rsid in re.split(r"[;,]", key):  # VCF IDs may hold several rsIDs
            genotypes[rsid] = value
    if not genotypes:
        raise ValueError(
            f"No genotypes with rsIDs could be read from {path.name} (read as {fmt}). "
            + ("The VCF needs rsIDs in its ID column and a GT for the first sample." if fmt == "vcf"
               else "Check the file, or name its type with --format.")
        )
    warnings = []
    if fmt == "vcf":
        warnings.append("A VCF often lists only the places where a person differs from the reference. "
                        "A locus that is 'not in the input' may be normal or may not have been read; the file cannot say which.")
        if failed:
            warnings.append(f"{len(failed)} record(s) with a failed FILTER were ignored.")
    return genotypes, fmt, warnings


def _vcf_failed_ids(path: Path) -> set[str]:
    failed = set()
    with open_genetic_file(path) as fh:
        for line in fh:
            cols = line.rstrip("\n").split("\t")
            if not line.startswith("#") and len(cols) > 6 and cols[6] not in ("PASS", ".", ""):
                failed.add(cols[2])
    return failed


def _af(value: float | None) -> str:
    return "unknown" if value is None else f"{value:.2g}"


def render_report(result: dict, source: str, warnings: list[str]) -> str:
    s = result["summary"]
    lines = ["# Clinical Variant Prioritizer Report", "", f"**{result['headline']}**", "",
             f"- Input: {source}", f"- Loci tested: {s['loci_tested']} of {s['panel_size']}", ""]
    if warnings:
        lines += ["## Read This First", ""] + [f"- {w}" for w in warnings] + [""]
    carried = [f for f in result["findings"] if f["category"] != "reference"]
    lines += ["## Carried Variants", ""]
    if carried:
        lines += ["| Gene | Variant | Genotype | Category | ClinVar | gnomAD frequency |", "|---|---|---|---|---|---|"]
        for f in carried:
            category = f["category"] + (" (possible compound het)" if f["possible_compound_het"] else "")
            lines.append(f"| {f['gene']} | {f['hgvs_p'] or f['hgvs_c'] or f['id']} ({f['id']}) | {f['genotype']} {f['zygosity']} "
                         f"| {category} | {f['clinvar_significance']} | {_af(f['gnomad_af'])} |")
        lines.append("")
        for f in carried:
            lines += [f"### {f['gene']} {f['hgvs_p'] or f['hgvs_c'] or f['id']}: {f['condition']}", "", f["rationale"], ""]
            for note in f["notes"]:
                lines += [f"> {note}", ""]
    else:
        lines += ["None of the tested variants is carried.", ""]
    lines += ["## Tested, Not Carried", ""]
    lines += [", ".join(f"{f['gene']} {f['hgvs_p'] or f['hgvs_c'] or f['id']}" for f in result["findings"]
                        if f["category"] == "reference") or "None.", ""]
    lines += ["## Not Tested", ""]
    if s["not_tested_loci"]:
        lines += ["Nothing can be said about these.", "", "| Gene | Variant | rsID | Why |", "|---|---|---|---|"]
        lines += [f"| {n['gene']} | {n['variant'] or ''} | {n['id']} | {n['reason']} |" for n in s["not_tested_loci"]] + [""]
    else:
        lines += ["None.", ""]
    lines += ["## Method", "", result["method"], "", "---", "", f"*{result['disclaimer']}*", ""]
    return "\n".join(lines)


def write_outputs(result: dict, out: Path, source: Path, fmt: str, warnings: list[str], command: list[str],
                  panel: Path, demo: bool) -> None:
    (out / "tables").mkdir(parents=True, exist_ok=True)
    label = "built-in demo (invented person)" if demo else source.name
    (out / "report.md").write_text(render_report(result, f"{label}, read as {fmt}", warnings), encoding="utf-8")
    write_result_json(
        out, result["skill"], result["version"],
        summary={**result["summary"], "headline": result["headline"], "warnings": warnings, "is_demo": demo},
        data={"findings": result["findings"], "method": result["method"], "disclaimer": result["disclaimer"]},
        input_checksum=sha256_file(source),
    )
    with open(out / "tables" / "findings.tsv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, COLUMNS, delimiter="\t", extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["findings"])
    with open(out / "tables" / "not_tested.tsv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, ("gene", "variant", "id", "reason"), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["summary"]["not_tested_loci"])
    write_commands_sh(out, shlex.join(command))
    write_environment_yml(out, "clawbio-clinical-variant-prioritizer", [])
    (out / "reproducibility" / "panel.sha256").write_text(f"{sha256_file(panel)}  {panel.name}\n", encoding="utf-8")
    names = ("report.md", "result.json", "tables/findings.tsv", "tables/not_tested.tsv",
             "reproducibility/environment.yml", "reproducibility/panel.sha256")
    write_checksums([out / n for n in names], out, anchor=out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a genotype file against a panel of known clinical variants")
    parser.add_argument("--input", type=Path, help="23andMe, AncestryDNA, MyHeritage or VCF file")
    parser.add_argument("--demo", action="store_true", help="Run on the built-in invented person")
    parser.add_argument("--output", type=Path, required=True, help="Folder for the report")
    parser.add_argument("--panel", type=Path, default=_DEFAULT_PANEL, help="Your own panel JSON instead of the built-in one")
    parser.add_argument("--format", default="auto", choices=["auto", "23andme", "ancestry", "myheritage", "vcf"])
    args = parser.parse_args(argv)
    if args.demo == bool(args.input):
        parser.error("give either --input FILE or --demo")

    source = DEMO_INPUT if args.demo else args.input
    try:
        if not source.is_file():
            raise ValueError(f"Input file not found: {source}")
        genotypes, fmt, warnings = read_genotypes(source, args.format)
        result = run(genotypes, {"panel_path": args.panel, "input_type": "sequencing" if fmt == "vcf" else "array"})
        if result["summary"]["loci_tested"] == 0:
            warnings.insert(0, "No panel locus could be read, so this run says nothing about the person.")
        command = ["python", "skills/clinical-variant-prioritizer/clinical_variant_prioritizer.py"]
        command += ["--demo"] if args.demo else ["--input", str(source), "--format", args.format]
        if args.panel != _DEFAULT_PANEL:
            command += ["--panel", str(args.panel)]
        write_outputs(result, args.output, source, fmt, warnings, command + ["--output", str(args.output)], args.panel, args.demo)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(result["headline"])
    print(f"Report: {args.output / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
