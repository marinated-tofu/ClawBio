#!/usr/bin/env python3
"""Rare High Impact Variants - count rare, high-impact variants carried in an annotated VCF.

A carried variant is counted as "rare high-impact" when:
  - the genotype carries that ALT allele, AND
  - its consequence is high-impact (nonsense / stop-gained, frameshift, splice
    donor/acceptor, start-lost, stop-lost, transcript ablation), AND
  - it has a documented population allele frequency below the threshold (default 1 per cent), AND
  - it passed the VCF FILTER.

Variants with no population frequency are listed separately: a missing frequency is not evidence of
rarity. The VCF must already carry consequences (ClinVar `MC`, VEP `CSQ`, SnpEff `ANN` or
`Consequence`) and population frequencies. This script annotates nothing and uses no network.
"""

import argparse
import csv
import gzip
import json
import math
import re
import shlex
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = SKILL_DIR.parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.report import skill_version  # noqa: E402
from clawbio.common.reproducibility import (  # noqa: E402
    write_checksums,
    write_commands_sh,
    write_environment_yml,
)
VERSION = skill_version(__file__)
DISCLAIMER = ("ClawBio is a research and educational tool. It is not a medical device "
             "and does not provide clinical diagnoses. Consult a healthcare professional "
             "before making any medical decisions.")

# Whole Sequence Ontology terms (never substrings: splice_donor_5th_base_variant is LOW impact), in
# VEP/SnpEff and ClinVar MC spelling. All are IMPACT HIGH in Ensembl's consequence table.
HIGH_IMPACT = {
    "transcript_ablation": "transcript_ablation",
    "splice_acceptor_variant": "splice_acceptor", "splice_acceptor": "splice_acceptor",
    "splice_donor_variant": "splice_donor", "splice_donor": "splice_donor",
    "stop_gained": "stop_gained", "nonsense": "nonsense",
    "frameshift_variant": "frameshift", "frameshift": "frameshift",
    "start_lost": "start_lost", "initiator_codon_variant": "initiator_codon", "initiator_codon": "initiator_codon",
    "stop_lost": "stop_lost",
}
# High impact, but not a class that MacArthur et al. 2012 count as loss of function.
NOT_CLASSIC_LOF = {"start_lost", "initiator_codon", "stop_lost"}
# Population frequencies, as INFO keys or as CSQ sub-fields. INFO `AF` is left out: callers use it for
# the frequency in the called samples. Inside CSQ, `AF` is the 1000 Genomes frequency.
AF_KEYS = {"af_tgp", "af_exac", "af_esp", "gnomad_af", "gnomade_af", "gnomadg_af", "af_grpmax", "max_af"}
CSQ_AF_KEYS = AF_KEYS | {"af"}
ANN_FIELDS = ["Allele", "Consequence", "IMPACT", "SYMBOL", "Gene", "Feature_type", "Feature"]
DEFAULT_MAX_AF = 0.01
ULTRA_RARE_AF = 0.001


def _threshold(text: str) -> float:
    value = float(text)
    if not 0 < value <= 1:
        raise argparse.ArgumentTypeError("must be above 0 and at most 1 (0.01 is 1 per cent)")
    return value


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, dest="input_file", help="Annotated VCF (.vcf or .vcf.gz)")
    parser.add_argument("--output", type=Path, help="Output directory")
    parser.add_argument("--max-af", type=_threshold, default=DEFAULT_MAX_AF,
                        help=f"Rarity threshold on population AF (default {DEFAULT_MAX_AF})")
    parser.add_argument("--sample", help="Sample to read in a multi-sample VCF (default: the first)")
    parser.add_argument("--demo", action="store_true", help="Run with synthetic demo data")
    return parser.parse_args()


def _open(path: Path):
    if str(path).endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8")
    return open(path, encoding="utf-8")


def _parse_info(info: str) -> dict:
    out = {}
    if info == ".":
        return out
    for field in info.split(";"):
        if "=" in field:
            k, v = field.split("=", 1)
            out[k] = v
        else:
            out[field] = True
    return out


def _zygosity(gt: str, alt_index: int = 1) -> str:
    """hom, het, hemi, partial (other allele not called), not_carried or no_call for one ALT."""
    alleles = re.split(r"[/|]", gt)
    copies = alleles.count(str(alt_index))
    uncalled = any(not a.isdigit() for a in alleles)
    if not copies:
        return "no_call" if uncalled else "not_carried"
    if uncalled:
        return "partial"
    if len(alleles) == 1:
        return "hemi"
    return "hom" if copies == len(alleles) else "het"


def _carries_alt(gt: str, alt_index: int = 1) -> bool:
    return _zygosity(gt, alt_index) not in ("no_call", "not_carried")


def _terms(consequence: str) -> list[str]:
    """Single terms of `SO:0001587|nonsense,SO:...` or `stop_gained&splice_region_variant`."""
    return [t.strip().lower() for t in re.split(r"[|,&]", consequence) if t.strip()]


def _high_term(consequence: str) -> str | None:
    """The most severe high-impact term, in the order of HIGH_IMPACT, or None."""
    found = set(_terms(consequence))
    return next((name for term, name in HIGH_IMPACT.items() if term in found), None)


def _is_high_impact(consequence: str) -> bool:
    return _high_term(consequence) is not None


def _frequencies(values: str, index: int, n_alts: int) -> tuple[list[float], str | None]:
    """Frequencies of one ALT from a comma list (one per ALT). Returns (values, problem)."""
    parts = values.split(",")
    if len(parts) != n_alts:
        return [], "the number of frequencies does not match the number of ALT alleles"
    found = []
    for text in parts[index].split("&"):  # VEP joins several values with &
        if text in ("", "."):
            continue
        try:
            value = float(text)
        except ValueError:
            return [], f"unreadable frequency {text!r}"
        if not math.isfinite(value) or not 0 <= value <= 1:
            return [], f"impossible frequency {text!r}"
        found.append(value)
    return found, None


def _transcripts(info: dict, formats: dict, ref: str, alts: list[str], index: int) -> list[dict]:
    """The CSQ (VEP) and ANN (SnpEff) predictions that belong to one ALT."""
    alt = alts[index].upper()
    names = {alt}
    if len({ref[0].upper(), *(a[0].upper() for a in alts)}) == 1:
        names.add(alt[1:] or "-")  # VEP drops the base that REF and every ALT share
    found = []
    for key, fields in formats.items():
        if not isinstance(info.get(key), str):
            continue
        for item in info[key].split(","):
            entry = dict(zip(fields, item.split("|")))
            if len(alts) == 1 or entry.get("Allele", "").upper() in names:
                found.append(entry)
    return found


def _read_allele(info: dict, formats: dict, ref: str, alts: list[str], index: int) -> dict:
    """Consequence, gene and population frequency of one ALT."""
    problems = []
    transcripts = _transcripts(info, formats, ref, alts, index)
    flat = next((info[k] for k in ("MC", "Consequence") if isinstance(info.get(k), str)), "")
    hits = [t for t in transcripts if _is_high_impact(t.get("Consequence", ""))]
    consequence = "&".join(dict.fromkeys(t.get("Consequence", "") for t in hits or transcripts))
    unresolved = False
    if flat and (not consequence or (not hits and len(alts) == 1 and _is_high_impact(flat))):
        consequence = flat
        # MC has no allele names, so on a multi-allelic line it cannot be given to one ALT.
        unresolved = len(alts) > 1 and _is_high_impact(flat)

    afs = {}
    for key, value in info.items():
        if key.lower() in AF_KEYS and isinstance(value, str):
            values, problem = _frequencies(value, index, len(alts))
            if problem:
                problems.append(f"{key}: {problem}")
            for v in values:
                afs[key] = max(v, afs.get(key, 0.0))
    for entry in transcripts:
        for key, value in entry.items():
            if key.lower() in CSQ_AF_KEYS and value:
                values, problem = _frequencies(value, 0, 1)
                if problem:
                    problems.append(f"{key}: {problem}")
                for v in values:
                    afs[key] = max(v, afs.get(key, 0.0))
    source = max(afs, key=afs.get) if afs else ""

    gene = str(info.get("GENEINFO") or info.get("SYMBOL") or "").split(":")[0].split("|")[0]
    if not gene and transcripts:
        gene = (hits or transcripts)[0].get("SYMBOL", "")
    clnsig = str(info.get("CLNSIG") or next((t["CLIN_SIG"] for t in transcripts if t.get("CLIN_SIG")), ""))
    return {
        "consequence": consequence, "gene": gene,
        "clnsig": clnsig, "clnsig_site_level": bool(clnsig) and len(alts) > 1,
        "pop_af": afs.get(source), "af_source": source, "problems": list(dict.fromkeys(problems)),
        "unresolved": unresolved,
        "transcripts": f"{len(hits)}/{len(transcripts)}" if transcripts else "",
        "loftee": next((t["LoF"] for t in hits if t.get("LoF")), ""),
    }


def validate_input(input_path: Path, sample: str | None = None) -> dict:
    """Parse an annotated VCF into one entry per ALT allele, with counts of what could not be read."""
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)
    variants, samples, seen = [], [], set()
    formats, column = {}, None
    skipped = duplicates = 0
    info_keys = set()
    with _open(input_path) as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            if not line:
                continue
            if line.startswith("##"):
                declared = re.match(r"##INFO=<ID=(CSQ|ANN),.*?Description=\"(.*)\"", line)
                if declared:
                    names = re.search(r"Format:\s*([^\"]+)", declared[2])
                    formats[declared[1]] = ([n.strip() for n in names[1].split("|")] if names
                                            and declared[1] == "CSQ" else ANN_FIELDS)
                continue
            if line.startswith("#CHROM"):
                samples = line.split("\t")[9:]
                if sample is not None and sample not in samples:
                    print(f"Error: no sample {sample!r}. The file has: {', '.join(samples) or 'no samples'}",
                          file=sys.stderr)
                    sys.exit(1)
                column = 9 + samples.index(sample) if sample is not None else (9 if samples else None)
                continue
            cols = line.split("\t")
            if len(cols) < 8 or not cols[1].isdigit() or not cols[3] or not cols[4]:
                skipped += 1
                continue
            if not samples and column is None and len(cols) > 9:
                column = 9  # headerless VCF body
            info = _parse_info(cols[7])
            info_keys |= info.keys()
            if isinstance(info.get("ANN"), str):
                formats.setdefault("ANN", ANN_FIELDS)
            gt = ""
            if column is not None and len(cols) > column:
                gt = dict(zip(cols[8].split(":"), cols[column].split(":"))).get("GT", "")
            alts = cols[4].split(",")
            for index, alt in enumerate(alts):
                if alt in (".", "*", "<NON_REF>", "<*>"):
                    continue  # no variant allele of its own
                key = (cols[0].removeprefix("chr"), cols[1], cols[3].upper(), alt.upper())
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                variants.append({
                    "chrom": cols[0], "pos": cols[1], "ref": cols[3], "alt": alt, "gt": gt,
                    "zygosity": _zygosity(gt, index + 1) if gt else "not given",
                    "filter": "" if cols[6] in ("PASS", ".", "") else cols[6],
                    "rsid": cols[2] if cols[2] not in (".", "") else "",
                    **_read_allele(info, formats, cols[3], alts, index),
                })
    return {
        "variants": variants, "source": input_path.name, "samples": samples,
        "sample": sample or (samples[0] if samples else ""), "skipped_lines": skipped, "duplicates": duplicates,
        "csq_without_header": "CSQ" in info_keys and "CSQ" not in formats,
        "caller_af_only": "AF" in info_keys and not any(v["pop_af"] is not None for v in variants),
    }


def _is_benign(clnsig: str) -> bool:
    terms = {t.strip().lower().replace("_", " ") for t in re.split(r"[/|,&;]", clnsig)}
    return bool(terms & {"benign", "likely benign"}) and "pathogenic" not in " ".join(terms)


def _notes(data: dict, result: dict) -> list[str]:
    """What a reader must know before using the number."""
    notes = []
    variants = data.get("variants", [])
    if data.get("skipped_lines"):
        notes.append(f"{data['skipped_lines']} line(s) are not VCF records and were skipped.")
    if data.get("csq_without_header"):
        notes.append("The file has CSQ values but no CSQ header line, so they could not be read.")
    if variants and not result["genotypes_present"]:
        notes.append("The file has no genotypes. The count is of variants in the file, not of variants a person carries.")
    if len(data.get("samples", [])) > 1:
        notes.append(f"The file has {len(data['samples'])} samples. Only {data['sample']} was counted; use --sample for another.")
    if result["not_called"]:
        notes.append(f"{result['not_called']} variant(s) have no genotype call and were not counted.")
    if result["no_consequence"]:
        notes.append(f"{result['no_consequence']} carried variant(s) have no consequence annotation and could not be assessed.")
    if data.get("caller_af_only"):
        notes.append("INFO `AF` is present but was not used: variant callers write the frequency in the called samples there, "
                     "not in a population. No population frequency was found.")
    elif result["high_impact_carried"] and result["high_impact_carried"] == result["high_impact_frequency_unknown"]:
        notes.append("No high-impact variant has a population frequency, so none could be called rare. Annotate with gnomAD first.")
    if result["unresolved"]:
        notes.append(f"{len(result['unresolved'])} carried allele(s) sit on a multi-allelic line whose high-impact consequence "
                     "names no allele. They were not counted. Split with `bcftools norm -m-any` before annotating.")
    if result["failed_filter"]:
        notes.append(f"{len(result['failed_filter'])} high-impact variant(s) failed the VCF FILTER and were not counted.")
    bad = [v for v in variants if v.get("problems")]
    if bad:
        notes.append("Unusable frequency: " + "; ".join(
            f"{v['chrom']}:{v['pos']} {v['ref']}>{v['alt']} ({v['problems'][0]})" for v in bad[:10]) + ".")
    benign = [f for f in result["findings"] if _is_benign(f["clnsig"])]
    if benign:
        notes.append(f"{len(benign)} counted variant(s) listed as benign in ClinVar: "
                     + ", ".join(f"{f['gene'] or '-'} {f['locus']}" for f in benign) + ".")
    if result["rarity_threshold"] > 0.05:
        notes.append(f"The threshold {result['rarity_threshold']} is {result['rarity_threshold']:.0%}, which is not rare. 1 per cent is 0.01.")
    return notes


def run_analysis(data: dict, max_af: float = DEFAULT_MAX_AF) -> dict:
    """Count carried, rare, high-impact variants.

    "Rare" needs a documented population frequency below the threshold. Variants with no frequency,
    with a failed FILTER, or whose allele cannot be resolved get their own lists and are not counted.
    """
    variants = data.get("variants", [])
    genotypes = any(v["zygosity"] != "not given" for v in variants)
    carried = not_called = no_consequence = high_impact_carried = 0
    findings, common, freq_unknown, failed_filter, unresolved = [], [], [], [], []
    by_consequence = {}
    by_rarity = {"ultra_rare": 0, "rare": 0}

    for v in variants:
        if v["zygosity"] == "not_carried":
            continue
        if v["zygosity"] == "no_call" or (genotypes and v["zygosity"] == "not given"):
            not_called += 1
            continue
        carried += 1
        if not v["consequence"]:
            no_consequence += 1
            continue
        cons = _high_term(v["consequence"])
        if cons is None:
            continue
        af = v["pop_af"]
        rec = {
            "gene": v["gene"], "rsid": v["rsid"],
            "locus": f"{v['chrom']}:{v['pos']} {v['ref']}>{v['alt']}",
            "consequence": cons, "zygosity": v["zygosity"],
            "population_af": af, "af_source": v["af_source"], "clnsig": v["clnsig"],
            "transcripts": v["transcripts"], "loftee": v["loftee"],
        }
        if v["clnsig_site_level"]:
            rec["clnsig"] += " (site, allele not stated)"
        if v["unresolved"]:
            unresolved.append({**rec, "rarity": "unresolved_allele"})
            continue
        if v["filter"]:
            failed_filter.append({**rec, "rarity": "failed_filter", "filter": v["filter"]})
            continue
        high_impact_carried += 1
        if af is None:
            freq_unknown.append({**rec, "rarity": "frequency_unknown"})
            continue
        if af >= max_af:
            common.append({**rec, "rarity": "common"})
            continue
        rec["rarity"] = "ultra_rare" if af < ULTRA_RARE_AF else "rare"
        by_rarity[rec["rarity"]] += 1
        by_consequence[cons] = by_consequence.get(cons, 0) + 1
        findings.append(rec)

    findings.sort(key=lambda f: (f["population_af"], f["gene"]))
    status = "ok" if variants or not data.get("skipped_lines") else "no_readable_variants"
    if variants and carried and no_consequence == carried:
        status = "no_consequence_annotation"
    result = {
        "skill": "rare-high-impact-variants",
        "version": VERSION,
        "status": status,
        "source": data.get("source", "unknown"),
        "sample": data.get("sample", ""),
        "genotypes_present": genotypes,
        "rarity_threshold": max_af,
        "variants_processed": len(variants),
        "carried_variants": carried,
        "not_called": not_called,
        "no_consequence": no_consequence,
        "high_impact_carried": high_impact_carried,
        "rare_high_impact_count": len(findings),
        "rare_classic_lof_count": sum(f["consequence"] not in NOT_CLASSIC_LOF for f in findings),
        "rare_homozygous_or_hemizygous": sum(f["zygosity"] in ("hom", "hemi") for f in findings),
        "high_impact_common": len(common),
        "high_impact_frequency_unknown": len(freq_unknown),
        "by_rarity": by_rarity,
        "by_consequence": by_consequence,
        "findings": findings,
        "common": common,
        "frequency_unknown": freq_unknown,
        "failed_filter": failed_filter,
        "unresolved": unresolved,
        "frequency_unknown_genes": sorted({r["gene"] for r in freq_unknown if r["gene"]}),
        "scope_note": ("Counts high-impact variants that the input VCF already annotates with a consequence and a "
                       "population frequency. A variant the annotation missed is not counted. 'Rare' and "
                       "'high-impact' do not mean disease-causing: healthy genomes carry about 100 genuine "
                       "loss-of-function variants (MacArthur et al. 2012), and more than half of the raw calls in "
                       "that study were errors or not true loss of function."),
        "disclaimer": DISCLAIMER,
    }
    result["notes"] = _notes(data, result)
    return result


def _table(records: list[dict]) -> list[str]:
    lines = ["| Gene | Locus | Consequence | Zygosity | Population AF | ClinVar |",
             "|------|-------|-------------|----------|---------------|---------|"]
    for r in records:
        af = "none" if r["population_af"] is None else f"{r['population_af']:.2g} ({r['af_source']})"
        extra = f" on {r['transcripts']} transcripts" if r["transcripts"] else ""
        extra += f", LOFTEE {r['loftee']}" if r["loftee"] else ""
        clnsig = r["clnsig"].replace("|", ", ").replace("_", " ") or "-"
        lines.append(f"| {r['gene'] or '-'} | {r['locus']} | {r['consequence']}{extra} | {r['zygosity']} | {af} | {clnsig} |")
    return lines + [""]


CSV_FIELDS = ["gene", "locus", "consequence", "zygosity", "population_af", "rarity", "clnsig",
              "rsid", "af_source", "transcripts", "loftee"]


def _write_csv(path: Path, records: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)


def write_report(result: dict, output_dir: Path) -> None:
    """Write report.md, result.json and the tables to output_dir."""
    tables = output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    (output_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    n = result["rare_high_impact_count"]
    r = result["by_rarity"]
    max_af = result["rarity_threshold"]
    unknown = result["high_impact_frequency_unknown"]
    where = "carried" if result["genotypes_present"] or not result["variants_processed"] else "in the file"
    report = [
        "# Rare High-Impact Variants Report",
        "",
        f"**Input**: {result.get('source', 'unknown')}",
        *([f"**Sample**: {result['sample']}"] if result["sample"] else []),
        f"**Rarity threshold**: population AF < {max_af}",
        "",
    ]
    if result["status"] != "ok":
        report += ["## No count: no variant record could be read", "",
                   "The input is not a tab-separated VCF. The zero in result.json is not a finding.", ""]
    else:
        report += [
            f"## {n} rare high-impact variant{'s' if n != 1 else ''} {where}",
            "",
            f"Of {result['carried_variants']} variants {where}, {result['high_impact_carried']} are high-impact. Of those:",
            "",
            f"- **{n} rare**, with a documented population frequency below {max_af} "
            f"(ultra-rare AF < {ULTRA_RARE_AF}: {r['ultra_rare']}; rare: {r['rare']})",
            f"- {result['high_impact_common']} common (documented AF at or above the threshold)",
            f"- {unknown} with no population frequency, so not confirmed rare",
            "",
            f"Of the {n} rare: {result['rare_classic_lof_count']} are classic loss-of-function types (nonsense, frameshift, "
            f"splice donor or acceptor), and {result['rare_homozygous_or_hemizygous']} are homozygous or hemizygous.",
            "",
        ]
    if result["notes"]:
        report += ["## Read This First", "", *(f"- {note}" for note in result["notes"]), ""]
    for title, key in (("Variants", "findings"), ("Frequency Unknown", "frequency_unknown"), ("Common", "common"),
                       ("Failed the VCF Filter", "failed_filter"), ("Allele Not Resolved", "unresolved")):
        if result[key]:
            report += [f"## {title}", "", *_table(result[key])]
    report += ["## Scope", "", result["scope_note"], "", f"*{result['disclaimer']}*", ""]
    (output_dir / "report.md").write_text("\n".join(report), encoding="utf-8")

    _write_csv(tables / "results.csv", result["findings"])
    _write_csv(tables / "all_high_impact.csv", [x for key in (
        "findings", "frequency_unknown", "common", "failed_filter", "unresolved") for x in result[key]])

    print(f"Report written to {output_dir / 'report.md'}")
    print(f"Results written to {output_dir / 'result.json'}")


def write_reproducibility(output_dir: Path, input_file: Path | None, max_af: float, sample: str | None = None) -> None:
    """Write reproducibility/ (commands.sh, environment.yml, checksums.sha256). No input_file means the demo."""
    cmd = ["python", "skills/rare-high-impact-variants/rare_high_impact_variants.py"]
    cmd += ["--demo"] if input_file is None else ["--input", str(input_file)]
    cmd += ["--output", str(output_dir), "--max-af", str(max_af)]
    if sample:
        cmd += ["--sample", sample]
    write_commands_sh(output_dir, shlex.join(cmd))
    env_path = write_environment_yml(output_dir, "clawbio-rare-high-impact-variants", [])
    outputs = [output_dir / "report.md", output_dir / "result.json", output_dir / "tables" / "results.csv",
               output_dir / "tables" / "all_high_impact.csv", env_path]
    write_checksums(outputs, output_dir, anchor=output_dir)


def main():
    args = parse_args()
    if not args.demo and not args.input_file:
        print("Error: provide --input <file> or --demo", file=sys.stderr)
        sys.exit(1)
    source = SKILL_DIR / "demo_input.txt" if args.demo else args.input_file
    output = args.output or (Path("/tmp/rare_high_impact_variants/demo") if args.demo else source.parent / "output")
    result = run_analysis(validate_input(source, args.sample), args.max_af)
    if result["status"] == "no_consequence_annotation":
        print("Error: no carried variant has a consequence annotation (MC, CSQ, ANN or Consequence), so high-impact variants "
              "cannot be counted. Annotate the VCF first, for example with VEP or SnpEff. No report was written.\n"
              + "\n".join(result["notes"]), file=sys.stderr)
        sys.exit(1)
    write_report(result, output)
    for note in result["notes"]:
        print(f"Note: {note}")
    write_reproducibility(output, None if args.demo else args.input_file, args.max_af, args.sample)


if __name__ == "__main__":
    main()
