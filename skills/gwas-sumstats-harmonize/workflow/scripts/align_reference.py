#!/usr/bin/env python
"""
scripts/align_reference.py

Stage 4: align alleles to a reference panel so that EA = reference ALT.

Reference: tab-separated with header CHR BP REF ALT [AF], AF = ALT frequency,
same genome build as the summary statistics. Per variant (matched on CHR:BP):
  aligned                 EA/NEA = ALT/REF                 unchanged
  swapped                 EA/NEA = REF/ALT                 swap, BETA = -BETA, EAF = 1 - EAF
  strand_flipped          revcomp(EA/NEA) = ALT/REF        reverse-complement alleles
  strand_flipped_swapped  revcomp(EA/NEA) = REF/ALT        reverse-complement + swap
  mismatch                anything else                    dropped
  not_in_reference        no reference row at CHR:BP       dropped with --drop-unmatched true, else kept
Palindromic SNVs (A/T, C/G) cannot be classified from alleles: reverse-strand
A/T looks exactly like a forward swap. They are resolved by frequency (EAF and
the reference ALT frequency on the same side of 0.5 -> EA is ALT) and dropped
as palindromic_unresolved when EAF or AF is missing or within 0.4-0.6.
Missing EAF is filled from the reference AF only after alignment, so the
frequency always belongs to the effect allele.

Without --reference the stage passes rows through unchanged.

Example:
    python scripts/align_reference.py \\
        --input results/qc_filter/cohort.tsv \\
        --reference resources/reference.tsv \\
        --out results/align_reference/cohort.tsv \\
        --summary-json results/align_reference/cohort.summary.json \\
        --drop-unmatched true
"""
import argparse
import json
import logging
import os
import shutil
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "lib"))
from harmonize_lib import (  # noqa: E402
    CANONICAL, classify_alignment, complement, correlation, fmt, is_palindromic, normalize_chr, read_table, resolve_palindromic,
    to_float, write_table,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def str2bool(value):
    v = str(value).strip().lower()
    if v in ("true", "1", "yes"):
        return True
    if v in ("false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError(f"not a boolean: {value!r}")


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True, help="Filtered canonical TSV from qc_filter")
    p.add_argument("--reference", help="Reference TSV (CHR BP REF ALT [AF]); omit or pass \"\" to pass through")
    p.add_argument("--out", required=True, help="Aligned canonical TSV")
    p.add_argument("--summary-json", required=True, help="Per-run summary JSON")
    p.add_argument("--drop-unmatched", type=str2bool, required=True,
                   help="Drop variants absent from the reference")
    return p.parse_args()


def load_reference(path):
    rows = read_table(path)
    missing = [c for c in ("CHR", "BP", "REF", "ALT") if not rows or c not in rows[0]]
    if missing:
        logger.error("reference %s must be a tab-separated file with the header CHR BP REF ALT [AF]; missing: %s",
                     path, ", ".join(missing))
        sys.exit(2)
    ref = defaultdict(list)
    for r in rows:
        alts = r["ALT"].upper().split(",")
        afs = (r.get("AF") or "").split(",")
        for i, alt in enumerate(alts):  # one entry per allele at a multi-allelic site
            ref[(normalize_chr(r["CHR"]), str(int(float(r["BP"]))))].append(
                (r["REF"].upper(), alt, afs[i] if len(afs) == len(alts) else ""))
    return ref


def reference_af(row, candidates):
    """Reference frequency of an aligned row's effect allele, for non-palindromic variants."""
    if is_palindromic(row["EA"], row["NEA"]):
        return None
    return next((to_float(af) for ref, alt, af in candidates if (row["EA"], row["NEA"]) == (alt, ref)), None)


def align(row, candidates, counts):
    """Return the aligned row, or None to drop it."""
    unresolved = False
    for ref, alt, af in candidates:
        case = classify_alignment(row["EA"], row["NEA"], ref, alt)
        if case == "palindromic":
            case = resolve_palindromic(row["EA"], row["NEA"], to_float(row["EAF"]), ref, alt, to_float(af))
            if case is None:
                unresolved = True
                continue
        if case == "mismatch":
            continue
        counts[case] += 1
        if case.startswith("strand_flipped"):
            row["EA"], row["NEA"] = complement(row["EA"]), complement(row["NEA"])
        if case.endswith("swapped"):
            row["EA"], row["NEA"] = row["NEA"], row["EA"]
            row["BETA"] = fmt(-float(row["BETA"]))
            eaf = to_float(row["EAF"])
            if eaf is not None:
                row["EAF"] = fmt(1 - eaf)
        if not row["EAF"] and to_float(af) is not None:
            row["EAF"] = af
            counts["eaf_filled"] += 1
        return row
    counts["palindromic_unresolved" if unresolved else "mismatch"] += 1
    return None


def main():
    args = parse_args()
    args.reference = args.reference or None  # the Snakemake rule passes "" for "no reference"
    rows = read_table(args.input)
    logger.info("Read %d rows from %s", len(rows), args.input)
    counts = Counter()
    warnings = []

    if not args.reference:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        shutil.copyfile(args.input, args.out)
        kept = rows
        logger.info("No reference given: passing %d rows through", len(rows))
    else:
        reference = load_reference(args.reference)
        logger.info("Loaded %d reference positions from %s", len(reference), args.reference)
        kept, freq = [], []
        for row in rows:
            candidates = reference.get((row["CHR"], row["BP"]))
            if not candidates:
                counts["not_in_reference"] += 1
                if not args.drop_unmatched:
                    kept.append(row)
                continue
            had_eaf = to_float(row["EAF"]) is not None
            aligned = align(row, candidates, counts)
            if aligned is not None:
                kept.append(aligned)
                af = reference_af(aligned, candidates) if had_eaf else None
                if af is not None:
                    freq.append((to_float(aligned["EAF"]), af))
        write_table(args.out, CANONICAL, kept)
        for k, v in sorted(counts.items()):
            logger.info("%s: %d", k, v)
        if rows and counts["not_in_reference"] > 0.5 * len(rows):
            warnings.append(f"{counts['not_in_reference']} of {len(rows)} variants are not in the reference. The usual "
                            "cause is a different genome build: check it before using this output.")
        if rows and counts["mismatch"] > 0.1 * len(rows):
            warnings.append(f"{counts['mismatch']} of {len(rows)} variants have alleles that do not fit the reference at "
                            "their position. The usual cause is a different genome build.")
        if len(freq) >= 20:
            r = correlation([a for a, _ in freq], [b for _, b in freq])
            far = sum(abs(a - b) > 0.2 for a, b in freq)
            if r < 0:
                warnings.append(
                    f"Effect-allele frequencies run opposite to the reference (correlation {r:.2f} over {len(freq)} "
                    "variants). The effect and other allele columns, or the frequency column, are probably the wrong way "
                    "round, which reverses the sign of every BETA. Do not use this output until that is settled.")
            elif far > 0.1 * len(freq):
                warnings.append(f"{far} of {len(freq)} effect-allele frequencies differ from the reference by more than "
                                "0.2. The reference may be from another ancestry, or some alleles are miscoded.")
        for w in warnings:
            logger.warning("%s", w)

    logger.info("%d in, %d dropped, %d kept", len(rows), len(rows) - len(kept), len(kept))
    summary = {
        "stage": "align_reference",
        "input": args.input,
        "reference": args.reference,
        "rows_in": len(rows),
        "rows_out": len(kept),
        "alignment": dict(sorted(counts.items())),
        "warnings": warnings,
        "params": {"drop_unmatched": args.drop_unmatched},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.summary_json)), exist_ok=True)
    with open(args.summary_json, "w") as fh:
        json.dump(summary, fh, indent=2)


if __name__ == "__main__":
    main()
