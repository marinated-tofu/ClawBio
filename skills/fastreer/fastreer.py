#!/usr/bin/env python3
"""
fastreer.py: Phylogenetic trees and distance matrices from VCF/FASTA via fastreeR.

Wraps the fastreeR hybrid Java/Python toolkit (https://github.com/gkanogiannis/fastreeR).
Requires: pip install fastreer   AND   Java 11+

Supported input formats:
  VCF file (biallelic/multiallelic SNPs, compressed or plain),
  FASTA file (aligned or unaligned sequences, compressed or plain), or
  PHYLIP distance matrix (for DIST2TREE)

Commands:
  VCF2TREE   - Newick tree from VCF (hierarchical clustering)
  VCF2DIST   - PHYLIP distance matrix from VCF (cosine dissimilarity)
  DIST2TREE  - Newick tree from PHYLIP distance matrix
  FASTA2DIST - D2S k-mer distance matrix from FASTA sequences

Usage:
  python fastreer.py --command VCF2TREE --input samples.vcf.gz --output /tmp/out
  python fastreer.py --command VCF2DIST --input samples.vcf.gz --threads 4 --output /tmp/out
  python fastreer.py --command FASTA2DIST --input seqs.fasta --kmer 5 --output /tmp/out
  python fastreer.py --command DIST2TREE --input distances.dist --output /tmp/out
  python fastreer.py --demo --output /tmp/fastreer_demo
"""

from __future__ import annotations

__version__ = "0.2.0"
__author__ = "Anestis Gkanogiannis"
__licence__ = "GPL-3.0"

import argparse
import gzip
import json
import re
import shutil
import subprocess
import sys
import textwrap
from datetime import datetime
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)

VALID_COMMANDS = {"VCF2TREE", "VCF2DIST", "DIST2TREE", "FASTA2DIST"}

# ── Synthetic demo data ───────────────────────────────────────────────────────

DEMO_VCF = """\
##fileformat=VCFv4.2
##FILTER=<ID=PASS,Description="All filters passed">
##contig=<ID=chr1,length=248956422>
##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE1\tSAMPLE2\tSAMPLE3\tSAMPLE4\tSAMPLE5
chr1\t10000\trs1\tA\tG\t100\tPASS\t.\tGT\t0/0\t0/1\t1/1\t0/1\t0/0
chr1\t20000\trs2\tC\tT\t100\tPASS\t.\tGT\t0/1\t1/1\t0/0\t0/1\t1/1
chr1\t30000\trs3\tG\tA\t100\tPASS\t.\tGT\t1/1\t0/1\t0/1\t0/0\t0/1
chr1\t40000\trs4\tT\tC\t100\tPASS\t.\tGT\t0/0\t0/0\t0/1\t1/1\t0/1
chr1\t50000\trs5\tA\tT\t100\tPASS\t.\tGT\t0/1\t0/1\t0/0\t0/1\t1/1
chr1\t60000\trs6\tC\tG\t100\tPASS\t.\tGT\t1/1\t0/0\t0/1\t0/1\t0/0
chr1\t70000\trs7\tG\tC\t100\tPASS\t.\tGT\t0/1\t1/1\t1/1\t0/0\t0/1
chr1\t80000\trs8\tT\tA\t100\tPASS\t.\tGT\t0/0\t0/1\t0/0\t1/1\t0/1
chr1\t90000\trs9\tA\tC\t100\tPASS\t.\tGT\t0/1\t0/0\t1/1\t0/1\t0/0
chr1\t100000\trs10\tC\tA\t100\tPASS\t.\tGT\t1/1\t0/1\t0/1\t0/0\t1/1
chr1\t110000\trs11\tG\tT\t100\tPASS\t.\tGT\t0/0\t1/1\t0/0\t0/1\t0/1
chr1\t120000\trs12\tT\tG\t100\tPASS\t.\tGT\t0/1\t0/1\t1/1\t1/1\t0/0
chr1\t130000\trs13\tA\tG\t100\tPASS\t.\tGT\t1/1\t0/0\t0/1\t0/1\t1/1
chr1\t140000\trs14\tC\tT\t100\tPASS\t.\tGT\t0/1\t1/1\t0/0\t0/0\t0/1
chr1\t150000\trs15\tG\tA\t100\tPASS\t.\tGT\t0/0\t0/1\t0/1\t1/1\t1/1
chr1\t160000\trs16\tT\tC\t100\tPASS\t.\tGT\t1/1\t0/0\t1/1\t0/1\t0/0
chr1\t170000\trs17\tA\tT\t100\tPASS\t.\tGT\t0/1\t0/1\t0/0\t1/1\t0/1
chr1\t180000\trs18\tC\tG\t100\tPASS\t.\tGT\t0/0\t1/1\t0/1\t0/0\t1/1
chr1\t190000\trs19\tG\tC\t100\tPASS\t.\tGT\t0/1\t0/1\t1/1\t0/1\t0/0
chr1\t200000\trs20\tT\tA\t100\tPASS\t.\tGT\t1/1\t0/0\t0/1\t1/1\t0/1
"""

DEMO_FASTA = """\
>SAMPLE1
ATGCGATCGATCGATCGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAG
>SAMPLE2
ATGCGATCGATCGATCGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAC
>SAMPLE3
ATGCGTTCGATCGATCGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAG
>SAMPLE4
ATGCGATCGATCGATCGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCAAGCTAG
>SAMPLE5
ATGCGATCGATCGATCGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAA
"""

# What fastreeR 2.4.0 computes for the demo inputs above, shown by --demo when fastreeR or Java is missing
DEMO_NEWICK = (
    "(((SAMPLE1:0.45,SAMPLE3:0.45):0.025,SAMPLE4:0.475):0.125,(SAMPLE2:0.325,SAMPLE5:0.325):0.275);"
)

DEMO_DIST_VCF = """\
5\t20
SAMPLE1\t0\t0.525\t0.45\t0.475\t0.45
SAMPLE2\t0.525\t0\t0.525\t0.55\t0.325
SAMPLE3\t0.45\t0.525\t0\t0.475\t0.6
SAMPLE4\t0.475\t0.55\t0.475\t0\t0.525
SAMPLE5\t0.45\t0.325\t0.6\t0.525\t0
"""

DEMO_DIST_FASTA = """\
5
SAMPLE1\t0\t0.0045781\t0.0242968\t0.0165934\t0.004276
SAMPLE2\t0.0045781\t0\t0.0288427\t0.0201906\t0.007843
SAMPLE3\t0.0242968\t0.0288427\t0\t0.041796\t0.0288356
SAMPLE4\t0.0165934\t0.0201906\t0.041796\t0\t0.0201584
SAMPLE5\t0.004276\t0.007843\t0.0288356\t0.0201584\t0
"""


# ── Pre-flight checks ─────────────────────────────────────────────────────────

def check_java() -> str | None:
    """Return java path or None if not found / version too old."""
    java = shutil.which("java")
    if not java:
        return None
    try:
        out = subprocess.check_output(
            ["java", "-version"], stderr=subprocess.STDOUT, text=True
        )
        # version string: 'openjdk version "17.0.x" ...' or 'java version "1.8.x" ...'
        m = re.search(r'"(\d+)[\.\d]*"', out)
        if m:
            major = int(m.group(1))
            if major == 1:
                # Legacy: "1.8" → 8
                m2 = re.search(r'"1\.(\d+)', out)
                major = int(m2.group(1)) if m2 else major
            if major < 11:
                return None  # too old
    except Exception:
        return None
    return java


def find_fastreer_bin() -> str | None:
    """Return path to the fastreeR binary, or None if not found.

    Checks both 'fastreeR' and 'fastreer' (package versions differ in casing).
    Prefers the venv's bin/ co-located with sys.executable so that an arbitrary
    binary on PATH cannot be substituted for the installed package.
    Falls back to PATH only when the interpreter is not inside a venv.
    """
    venv_dir = Path(sys.executable).parent
    for name in ("fastreeR", "fastreer"):
        candidate = venv_dir / name
        if candidate.exists():
            return str(candidate)
    # PATH fallback — only reached when running outside a venv
    for name in ("fastreeR", "fastreer"):
        found = shutil.which(name)
        if found:
            return found
    return None


def fastreer_version(bin_path: str | None) -> str:
    """What `fastreeR --version` says. The program's number can lag behind the PyPI release."""
    if not bin_path:
        return "not installed"
    try:
        out = subprocess.run([bin_path, "--version"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    found = re.search(r"version:\s*(\d[\d.]*(?: \(backend: [\d.]+\))?)", out.stdout + out.stderr)
    return found.group(1) if found else "unknown"


# ── Input checks ──────────────────────────────────────────────────────────────

MAX_CHECKED = 20_000  # variants read for the missing-genotype rates


def _open(path: Path):
    return gzip.open(path, "rt") if path.suffix in (".gz", ".bgz") else open(path, encoding="utf-8")


def inspect_vcf(path: Path) -> dict:
    """Samples, number of variants, missing rates, and notes on what changes the distances. ValueError if unusable."""
    samples, n, checked, missing, filtered, phased = None, 0, 0, [], {}, False
    with _open(path) as fh:
        for line in fh:
            if line.startswith("##") or not line.strip():
                continue
            cols = line.rstrip("\n").split("\t")
            if line.startswith("#CHROM"):
                samples = cols[9:]
                if len(samples) < 2:
                    raise ValueError(f"{path.name} has {len(samples)} sample column(s); at least 2 are needed.")
                missing = [0] * len(samples)
                continue
            if samples is None:
                raise ValueError(f"{path.name} is not a VCF: no #CHROM line.")
            n += 1
            if cols[6] not in ("PASS", "."):
                filtered[cols[6]] = filtered.get(cols[6], 0) + 1
            if checked == MAX_CHECKED:
                continue
            checked += 1
            keys = cols[8].split(":") if len(cols) > 8 else []
            if "GT" not in keys:
                raise ValueError(f"{path.name} has no GT field at {cols[0]}:{cols[1]}.")
            at = keys.index("GT")
            for k, cell in enumerate(cols[9:]):
                parts = cell.split(":")
                gt = parts[at] if len(parts) > at else "."
                missing[k] += "." in gt
                phased = phased or ("|" in gt and len(set(gt.split("|"))) > 1)
    if samples is None:
        raise ValueError(f"{path.name} is not a VCF: no #CHROM line.")
    if not n:
        raise ValueError(f"{path.name} holds no variants.")
    rates = {s: m / checked for s, m in zip(samples, missing)}
    notes = []
    high = sorted((s for s in samples if rates[s] > 0.05), key=lambda s: -rates[s])
    if high:
        worst = rates[high[0]]
        notes.append(
            "Missing genotypes count as distance. Samples with more than 5% missing: "
            + ", ".join(f"{s} ({rates[s]:.0%})" for s in high[:10]) + (f" and {len(high) - 10} more" if len(high) > 10 else "")
            + f". {high[0]} would be at distance {1 - (1 - worst) ** 0.5:.2f} from a complete copy of itself. Leave such samples out, or "
            "keep only variants called in everyone, before reading anything into their place in the tree.")
    if phased:
        notes.append("The genotypes are phased, and fastreeR compares first allele with first allele: 0|1 and 1|0 count as different. "
                     "For distances between genotypes, remove the phase first.")
    if filtered:
        notes.append(f"{sum(filtered.values())} of {n} variants did not pass the filters ({', '.join(sorted(filtered)[:5])}). "
                     "fastreeR uses them all.")
    if n < 1000:
        notes.append(f"Only {n} variants: small differences between distances mean little.")
    return {"samples": samples, "n_variants": n, "missing_rate": {s: round(v, 4) for s, v in rates.items()}, "notes": notes}


def inspect_input(path: Path, command: str) -> dict:
    if command.startswith("VCF"):
        return inspect_vcf(path)
    with _open(path) as fh:
        lines = [line.rstrip("\n") for line in fh if line.strip()]
    if command == "FASTA2DIST":
        samples = [line[1:].split()[0] for line in lines if line.startswith(">") and line[1:].strip()]
        if len(samples) < 2:
            raise ValueError(f"{path.name} has {len(samples)} sequence(s); at least 2 are needed.")
    else:
        samples = [line.split()[0] for line in lines[1:]]
        if not lines or not re.match(r"\d+(\s|$)", lines[0]) or int(lines[0].split()[0]) != len(samples):
            raise ValueError(f"{path.name} is not a PHYLIP distance matrix: the first line must give the number of samples.")
    return {"samples": samples, "n_variants": 0, "missing_rate": {}, "notes": []}


# ── Core runner ───────────────────────────────────────────────────────────────

def run_fastreer(
    command: str,
    input_file: Path,
    output_dir: Path,
    args,
    *,
    allow_synthetic: bool = False,
) -> dict:
    """Run fastreeR and return a dict with output paths and metadata.

    When allow_synthetic=False (the default for real input), the function exits
    with a clear error if fastreeR or Java 11+ is missing. Synthetic fallback is
    only permitted during --demo mode (allow_synthetic=True) so that simulated
    data is never silently presented as computed results.
    """
    info = inspect_input(input_file, command)

    bin_path = find_fastreer_bin()
    java = check_java()

    if bin_path and java:
        return _run_real_fastreer(command, input_file, output_dir, args, info, bin_path)

    missing = []
    if not bin_path:
        missing.append("fastreeR binary (pip install fastreer)")
    if not java:
        missing.append("Java 11+")

    if not allow_synthetic:
        sys.exit(
            f"ERROR: {' and '.join(missing)} not found. "
            "Install the missing dependencies and re-run.\n"
            "  pip install fastreer          # Python wrapper\n"
            "  sudo apt install default-jre  # Java (Debian/Ubuntu)\n"
            "  brew install openjdk@17       # Java (macOS)\n"
            "Nothing was computed. --demo shows an example report."
        )

    print(
        f"[fastreer] WARNING: {' and '.join(missing)} not found; "
        "showing the saved fastreeR result for the demo data.",
        file=sys.stderr,
    )
    return _generate_synthetic_output(command, input_file, output_dir, info)


def _run_real_fastreer(
    command: str, input_file: Path, output_dir: Path, args, info: dict, bin_path: str
) -> dict:
    """Call the real fastreeR CLI: fastreeR [--mem N] COMMAND -i input -o output [flags]"""
    if command in ("VCF2TREE", "DIST2TREE"):
        out_file = output_dir / "tree.nwk"
    else:
        out_file = output_dir / "distances.dist"

    out_file.unlink(missing_ok=True)  # never report the file of an earlier run

    # Top-level flags come before the subcommand
    cmd = [bin_path, "--mem", str(args.mem)]

    # Subcommand and its flags
    cmd += [command, "-i", str(input_file), "-o", str(out_file)]

    if command in ("VCF2DIST", "VCF2TREE"):
        cmd += ["-t", str(args.threads)]
        if args.verbose:
            cmd += ["-v"]
        if getattr(args, "window_bp", None):
            cmd += ["--window-bp", str(args.window_bp)]
        if getattr(args, "window_variants", None):
            cmd += ["--window-variants", str(args.window_variants)]
    if command == "VCF2TREE" and args.bootstrap:
        cmd += ["-b", str(args.bootstrap)]
    if command == "FASTA2DIST":
        cmd += ["-t", str(args.threads), "-k", str(args.kmer)]
        if args.verbose:
            cmd += ["-v"]
    if command == "DIST2TREE" and args.verbose:
        cmd += ["-v"]

    raw_timeout = getattr(args, "timeout", 900)
    timeout = raw_timeout if raw_timeout > 0 else None  # 0 means no limit
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        sys.exit(
            f"ERROR: fastreeR did not finish within {raw_timeout}s. "
            "Increase --timeout or use --timeout 0 to disable the limit."
        )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        sys.exit(f"[fastreer] fastreeR exited with code {result.returncode}")

    output_text = out_file.read_text() if out_file.exists() else ""
    lost = [s for s in info["samples"] if s not in output_text]
    if not output_text.strip() or lost:
        # fastreeR ends with exit code 0 after many errors
        out_file.unlink(missing_ok=True)
        print(result.stdout + result.stderr, file=sys.stderr)
        sys.exit("ERROR: fastreeR gave no usable result" + (f"; missing: {', '.join(lost[:5])}" if output_text.strip() else "")
                 + ". Its messages are above.")
    return {
        "command": command,
        "input_file": str(input_file),
        "output_dir": str(output_dir),
        **info,
        "windowed": bool(getattr(args, "window_bp", None) or getattr(args, "window_variants", None)),
        "bootstrap": args.bootstrap,
        "kmer": args.kmer,
        "version": fastreer_version(bin_path),
        "output_file": str(out_file),
        "output_content": output_text,
        "synthetic": False,
    }


def _generate_synthetic_output(
    command: str, input_file: Path, output_dir: Path, info: dict
) -> dict:
    """Write the saved fastreeR result for the demo input."""
    if command in ("VCF2TREE", "DIST2TREE"):
        out_file = output_dir / "tree.nwk"
        content = DEMO_NEWICK
    else:
        out_file = output_dir / "distances.dist"
        content = DEMO_DIST_FASTA if command == "FASTA2DIST" else DEMO_DIST_VCF

    out_file.write_text(content)
    return {
        "command": command,
        "input_file": str(input_file),
        "output_dir": str(output_dir),
        **info,
        "windowed": False,
        "bootstrap": 0,
        "version": "PyPI release 2.4.0 (saved result)",
        "output_file": str(out_file),
        "output_content": content,
        "synthetic": True,
    }


def _closest_and_farthest(matrix: str) -> str:
    rows = [line.split("\t") for line in matrix.splitlines()[1:]]
    pairs = [(float(row[k + 1]), rows[k][0], row[0]) for i, row in enumerate(rows) for k in range(i)]
    if not pairs:
        return ""
    (low, a, b), (high, c, d) = min(pairs), max(pairs)
    return f"Closest pair: {a} and {b} ({low:g}). Farthest pair: {c} and {d} ({high:g})."


# ── Report generation ─────────────────────────────────────────────────────────

def write_report(result: dict, output_dir: Path) -> None:
    command = result["command"]
    samples = result["samples"]
    n_samples = len(samples)
    n_variants = result.get("n_variants", 0)
    synthetic_note = (
        "\n> **Note**: fastreeR or Java 11+ was not found. The result below was saved from fastreeR (PyPI release 2.4.0) for this synthetic demo "
        "data. Nothing was computed in this run.\n"
        if result.get("synthetic")
        else ""
    )

    synthetic_note += "".join(f"\n> **Warning**: {note}\n" for note in result.get("notes", []))
    content = result.get("output_content", "").strip()
    windowed = result.get("windowed")
    window_text = (f"The file holds {content.count('# window')} results, one per window, each after a `# window` line.\n"
                   if windowed else "")

    sample_list = "\n".join(f"  - {s}" for s in samples[:20])
    if len(samples) > 20:
        sample_list += f"\n  - ... ({len(samples) - 20} more)"

    if command in ("VCF2TREE", "DIST2TREE"):
        output_section = f"""## Phylogenetic Tree

**Output format**: Newick
**File**: `tree.nwk`

```newick
{content[:500]}{" ... (shortened, see the file)" if len(content) > 500 else ""}
```

{window_text}The tree was built by hierarchical clustering with complete linkage: two groups join at the largest distance between their
members. All samples end at the same height. The height of a node is that distance, so the path between two samples in the tree is twice
the height of the node that joins them. This is a clustering, not a model of evolution, and its root carries no evidence.
{"Numbers at the nodes are bootstrap percentages." if result.get("bootstrap") else "No bootstrap was run, so nothing here says how stable the groups are."}
"""
    else:
        dist_lines = content.splitlines()
        header = dist_lines[0] if dist_lines else ""
        preview = "\n".join(dist_lines[:7])
        extremes = "" if windowed else _closest_and_farthest(content)
        meaning = (f"D2S distances of {result.get('kmer', 4)}-mer counts: 0 means the same k-mer content. They are not substitutions per site."
                   if command == "FASTA2DIST" else
                   "With all genotypes called, a distance is the share of alleles that differ between two samples: 0 identical, 1 all different.")
        output_section = f"""## Distance Matrix

**Output format**: PHYLIP
**File**: `distances.dist`
**Header**: `{header}`

```
{preview}
```

{window_text}{meaning}
{extremes}
"""

    report = f"""# fastreer Report

**Command**: `{command}`
**Input**: `{Path(result["input_file"]).name}`
**Samples**: {n_samples}
**Variants**: {n_variants if n_variants else "N/A"}
**Date**: {datetime.now().strftime("%Y-%m-%d %H:%M")}
**fastreeR version**: {result.get('version', 'unknown')}
{synthetic_note}
## Samples ({n_samples})

{sample_list if sample_list else "_No samples detected_"}

{output_section}
## Interpretation

{"The Newick tree can be visualised in tools such as FigTree, iTOL, or Dendroscope." if command in ("VCF2TREE", "DIST2TREE") else "The distance matrix can be used as input for DIST2TREE to generate a phylogenetic tree, or imported into R/Python for hierarchical clustering and visualisation."}

## Install / Requirements

```bash
pip install fastreer      # Python wrapper
# Java 11+ is also required:
sudo apt install default-jre    # Debian/Ubuntu
brew install openjdk@17          # macOS
```

## Citation

Gkanogiannis A (2016) A scalable assembly-free variable selection algorithm for
biomarker discovery from metagenomes. *BMC Bioinformatics* 17, 311.
https://doi.org/10.1186/s12859-016-1186-3

---

*{DISCLAIMER}*
"""

    (output_dir / "report.md").write_text(report)


def write_result_json(result: dict, output_dir: Path) -> None:
    payload = {
        "command": result["command"],
        "input_file": Path(result["input_file"]).name,
        "output_dir": Path(result["output_dir"]).name,
        "samples": result["samples"],
        "n_samples": len(result["samples"]),
        "n_variants": result.get("n_variants", 0),
        "missing_rate": result.get("missing_rate", {}),
        "warnings": result.get("notes", []),
        "output_file": Path(result.get("output_file", "")).name,
        "synthetic_demo": result.get("synthetic", False),
        "fastreer_version": result.get("version", "unknown"),
        "timestamp": datetime.now().isoformat(),
    }
    (output_dir / "result.json").write_text(json.dumps(payload, indent=2))


def write_reproducibility(args, input_file: Path, output_dir: Path) -> None:
    repro = output_dir / "reproducibility"
    repro.mkdir(exist_ok=True)

    cmd_args: list[str | ReproPath] = ["--command", args.command]
    if getattr(args, "demo", False):
        # The demo generates its own input inside the output dir and may fall back
        # to synthetic output. Recording that file as --input would replay on the
        # strict path, which fails precisely when the fallback was needed.
        cmd_args.append("--demo")
    else:
        input_path = Path(input_file).resolve()
        if input_path.is_relative_to(Path(output_dir).resolve()):
            anchor = "output_dir"
        elif input_path.is_relative_to(_PROJECT_ROOT):
            anchor = "repo_root"
        else:
            anchor = "auto"
        cmd_args += ["--input", ReproPath(input_path, anchor)]
    cmd_args += [
        "--output", ReproPath(Path(output_dir), "output_dir"),
        "--threads", str(args.threads),
        "--mem", str(args.mem),
    ]
    if args.bootstrap:
        cmd_args += ["--bootstrap", str(args.bootstrap)]
    if args.kmer != 4:
        cmd_args += ["--kmer", str(args.kmer)]
    if args.window_bp:
        cmd_args += ["--window-bp", str(args.window_bp)]
    if getattr(args, "window_variants", None):
        cmd_args += ["--window-variants", str(args.window_variants)]

    java_ver = "not found"
    java = shutil.which("java")
    if java:
        try:
            java_ver = subprocess.check_output(
                ["java", "-version"], stderr=subprocess.STDOUT, text=True
            ).strip().splitlines()[0]
        except Exception:
            pass

    pip_out = ""
    try:
        pip_out = subprocess.check_output(
            [sys.executable, "-m", "pip", "show", "fastreer"], text=True
        )
    except Exception:
        pip_out = "fastreer not installed"

    write_environment_yml(
        output_dir,
        env_name="clawbio-fastreer",
        pip_deps=["fastreer>=2.2.0"],
        conda_deps=["openjdk>=11"],
    )
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/fastreer/fastreer.py"),
            args=cmd_args,
            comment="Reproduce this fastreer run",
        ),
        repo_root=_PROJECT_ROOT,
    )
    write_checksums(
        [
            output_dir / "report.md",
            output_dir / "result.json",
            output_dir / "tree.nwk",
            output_dir / "distances.dist",
        ],
        output_dir,
        anchor=output_dir,
    )
    (repro / "environment.txt").write_text(
        f"# fastreer environment snapshot\n"
        f"# Generated: {datetime.now().isoformat()}\n\n"
        f"## Java\n{java_ver}\n\n"
        f"## Python package\n{pip_out}\n"
    )


# ── Demo mode ─────────────────────────────────────────────────────────────────

def run_demo(args) -> None:
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    command = args.command or "VCF2TREE"

    if command == "FASTA2DIST":
        demo_file = output_dir / "demo_sequences.fasta"
        demo_file.write_text(DEMO_FASTA)
    elif command == "DIST2TREE":
        demo_file = output_dir / "demo_distances.dist"
        demo_file.write_text(DEMO_DIST_VCF)
    else:
        demo_file = output_dir / "demo_samples.vcf"
        demo_file.write_text(DEMO_VCF)

    print(f"[fastreer] Demo mode: running {command} on synthetic data ({demo_file.name})")

    result = run_fastreer(command, demo_file, output_dir, args, allow_synthetic=True)
    write_report(result, output_dir)
    write_result_json(result, output_dir)
    write_reproducibility(args, demo_file, output_dir)

    print(f"[fastreer] Done. Output written to: {output_dir}")
    print(f"  report.md:      summary report")
    print(f"  result.json:    machine-readable metadata")
    if command in ("VCF2TREE", "DIST2TREE"):
        print(f"  tree.nwk:       Newick phylogenetic tree")
    else:
        print(f"  distances.dist: PHYLIP distance matrix")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="fastreer: phylogenetic trees and distance matrices from VCF/FASTA",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(f"""
            Commands:
              VCF2TREE   Newick tree from VCF (default)
              VCF2DIST   PHYLIP distance matrix from VCF
              DIST2TREE  Newick tree from distance matrix (PHYLIP input)
              FASTA2DIST D2S k-mer distance matrix from FASTA

            Examples:
              python fastreer.py --command VCF2TREE --input samples.vcf.gz --output /tmp/out
              python fastreer.py --command VCF2DIST --input samples.vcf.gz --threads 4 --output /tmp/out
              python fastreer.py --command FASTA2DIST --input seqs.fasta --kmer 5 --output /tmp/out
              python fastreer.py --demo --output /tmp/fastreer_demo
        """),
    )

    parser.add_argument(
        "--command",
        choices=sorted(VALID_COMMANDS),
        default="VCF2TREE",
        help="fastreer command to run (default: VCF2TREE)",
    )
    parser.add_argument("--input", help="Input file (VCF, FASTA, or PHYLIP dist); omit with --demo")
    parser.add_argument("--output", help="Output directory")
    parser.add_argument("--demo", action="store_true", help="Run with built-in synthetic data")
    parser.add_argument("--threads", type=int, default=1, help="Number of threads (default: 1)")
    parser.add_argument("--mem", type=int, default=256, help="JVM heap size in MB (default: 256)")
    parser.add_argument(
        "--bootstrap", type=int, default=0, help="Bootstrap replicates for VCF2TREE (default: 0)"
    )
    parser.add_argument("--kmer", type=int, default=4, help="K-mer size for FASTA2DIST (default: 4)")
    parser.add_argument("--window-bp", type=int, dest="window_bp", help="Window size in bp for windowed output")
    parser.add_argument("--window-variants", type=int, dest="window_variants", help="Window size in variant count")
    parser.add_argument(
        "--timeout", type=int, default=900,
        help="Subprocess timeout in seconds (default: 900 = 15 min); 0 disables"
    )
    parser.add_argument("--verbose", action="store_true", help="Verbose output")

    args = parser.parse_args()
    windowed = args.window_bp or args.window_variants
    if args.window_bp and args.window_variants:
        parser.error("--window-bp and --window-variants cannot be used together")
    if windowed and not args.command.startswith("VCF"):
        parser.error(f"windows and {args.command} cannot be used together")
    if args.bootstrap and (args.command != "VCF2TREE" or windowed):
        parser.error("--bootstrap works for VCF2TREE without windows; these options cannot be used together")

    if args.demo:
        run_demo(args)
        return

    if not args.input:
        parser.error("--input is required unless --demo is used")

    input_file = Path(args.input)
    if not input_file.exists():
        sys.exit(f"ERROR: input file not found: {input_file}")

    if not args.output:
        parser.error("--output is required to specify output directory")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[fastreer] Running {args.command} on {input_file.name}")
    try:
        result = run_fastreer(args.command, input_file, output_dir, args, allow_synthetic=False)
    except (ValueError, OSError, IndexError) as exc:
        sys.exit(f"ERROR: {exc}")
    write_report(result, output_dir)
    write_result_json(result, output_dir)
    write_reproducibility(args, input_file, output_dir)

    print(f"[fastreer] Done. Output written to: {output_dir}")


if __name__ == "__main__":
    main()
