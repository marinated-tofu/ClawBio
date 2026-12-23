#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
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

SKILL_DIR = Path(__file__).resolve().parent
DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device "
    "and does not provide clinical diagnoses. Consult a healthcare professional "
    "before making any medical decisions."
)
REQUIRED_COLUMNS = {"guide_id", "gene", "control_count", "treatment_count", "essentiality", "druggability"}
COUNT_COLUMNS = ("control_count", "treatment_count")
ANNOTATION_COLUMNS = ("essentiality", "druggability")
ANNOTATION_MIN, ANNOTATION_MAX = 0.0, 1.0

# A guide is low coverage below this many reads across both conditions.
LOW_COUNT_READS = 100.0

# A gene needs this many guides above LOW_COUNT_READS before the score is
# allowed to call it a hit. Below it the gene keeps its score but is reported
# as "watch" with a reason. Two is the smallest number that is not a single
# guide; it is a ClawBio design choice, not a published cutoff. See SKILL.md.
MIN_WELL_COVERED_GUIDES = 2

# Why a gene was held at "watch" regardless of its score. The keys go into
# result.json and the gene table; the text is for the report.
PRIORITY_REASONS = {
    "insufficient_guides": f"fewer than {MIN_WELL_COVERED_GUIDES} guides",
    "low_coverage": f"fewer than {MIN_WELL_COVERED_GUIDES} guides above {LOW_COUNT_READS:g} reads",
}


def _check_value(column: str, value: float, where: str) -> float:
    """Reject a value the triage arithmetic cannot mean anything about.

    A NaN makes every comparison in `sorted()` false, so `_median` would
    return whichever guide the row order left in the middle; an infinity
    carries straight through the weighted sum into the score; a negative
    control count makes `control + 1.0` zero. None of the three is a count or
    an annotation, so they are refused here rather than scored.
    """
    if not math.isfinite(value):
        raise ValueError(f"{where}: column {column} must be a finite number, got {value}")
    if column in COUNT_COLUMNS and value < 0:
        raise ValueError(f"{where}: column {column} must not be negative, got {value}")
    if column in ANNOTATION_COLUMNS and not ANNOTATION_MIN <= value <= ANNOTATION_MAX:
        raise ValueError(
            f"{where}: column {column} must be between {ANNOTATION_MIN:g} and "
            f"{ANNOTATION_MAX:g}, got {value}"
        )
    return value


def load_counts(path: Path) -> list[dict[str, str | float]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Input is missing required columns: {sorted(missing)}")
        rows: list[dict[str, str | float]] = []
        seen: set[str] = set()
        for raw in reader:
            row: dict[str, str | float] = {"guide_id": raw["guide_id"], "gene": raw["gene"]}
            for column in sorted(REQUIRED_COLUMNS - {"guide_id", "gene"}):
                try:
                    value = float(raw[column])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Row {reader.line_num}: column {column} must be numeric") from exc
                row[column] = _check_value(column, value, f"Row {reader.line_num}")
            if row["guide_id"] in seen:
                raise ValueError(
                    f"Row {reader.line_num}: guide_id {row['guide_id']!r} appears more than once"
                )
            seen.add(row["guide_id"])
            rows.append(row)
    if not rows:
        raise ValueError("Input contains no guides")
    return rows


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _priority(score: float, median_log2fc: float) -> str:
    if score >= 1.35 and median_log2fc <= -1.0:
        return "high"
    return "medium" if score >= 0.75 else "watch"


def triage_genes(rows: list[dict[str, str | float]]) -> dict:
    guides = []
    grouped: dict[str, list[dict[str, str | float | bool]]] = {}

    # One row per guide. A repeated guide_id would count one sgRNA twice,
    # which both skews the median and lets a single guide clear the
    # MIN_WELL_COVERED_GUIDES gate below.
    seen: set[str] = set()
    repeated: set[str] = set()
    for row in rows:
        guide_id = str(row["guide_id"])
        if guide_id in seen:
            repeated.add(guide_id)
        seen.add(guide_id)
    if repeated:
        raise ValueError(f"guide_id appears more than once: {sorted(repeated)}")

    for row in rows:
        where = f"Guide {row['guide_id']!r}"
        control = _check_value("control_count", float(row["control_count"]), where)
        treated = _check_value("treatment_count", float(row["treatment_count"]), where)
        for column in ANNOTATION_COLUMNS:
            _check_value(column, float(row[column]), where)
        log2fc = math.log2((treated + 1.0) / (control + 1.0))
        guide = {
            **row,
            "log2_fold_change": round(log2fc, 3),
            "low_count": control + treated < LOW_COUNT_READS,
        }
        guides.append(guide)
        grouped.setdefault(str(row["gene"]), []).append(guide)

    genes = []
    for gene, gene_guides in grouped.items():
        median_log2fc = _median([float(guide["log2_fold_change"]) for guide in gene_guides])
        essentiality = sum(float(guide["essentiality"]) for guide in gene_guides) / len(gene_guides)
        druggability = sum(float(guide["druggability"]) for guide in gene_guides) / len(gene_guides)
        depletion = max(0.0, -median_log2fc)
        score = (0.55 * depletion) + (0.25 * druggability) + (0.20 * essentiality)
        low_count_guides = sum(1 for guide in gene_guides if guide["low_count"])
        well_covered = len(gene_guides) - low_count_guides
        if len(gene_guides) < MIN_WELL_COVERED_GUIDES:
            reason = "insufficient_guides"
        elif well_covered < MIN_WELL_COVERED_GUIDES:
            reason = "low_coverage"
        else:
            reason = None
        priority = _priority(score, median_log2fc) if reason is None else "watch"
        genes.append(
            {
                "gene": gene,
                "guide_count": len(gene_guides),
                "median_log2_fold_change": round(median_log2fc, 3),
                "essentiality": round(essentiality, 3),
                "druggability": round(druggability, 3),
                "low_count_guides": low_count_guides,
                "well_covered_guides": well_covered,
                "priority_score": round(score, 3),
                "priority": priority,
                "priority_reason": reason,
            }
        )

    genes.sort(key=lambda item: (-float(item["priority_score"]), str(item["gene"])))
    top_hits = [gene for gene in genes if gene["priority"] in {"high", "medium"}]
    return {
        "skill": "crispr-screen-triage",
        "summary": {
            "gene_count": len(genes),
            "guide_count": len(guides),
            "top_hit_count": len(top_hits),
            "withheld_gene_count": sum(1 for gene in genes if gene["priority_reason"] is not None),
        },
        "guides": guides,
        "genes": genes,
        "top_hits": top_hits,
        "disclaimer": DISCLAIMER,
    }


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def repro_command(input_path: Path, output_dir: Path, demo: bool) -> ReproCommand:
    args: list[str | ReproPath] = ["--demo"] if demo else [
        "--input",
        ReproPath(input_path, "repo_root" if input_path.is_relative_to(_PROJECT_ROOT) else "auto"),
    ]
    args += ["--output", ReproPath(output_dir, "output_dir")]
    return ReproCommand(
        script_path=Path("skills/crispr-screen-triage/crispr_screen_triage.py"),
        args=args,
        comment="Reproduce this crispr-screen-triage run",
    )


def write_repro_bundle(input_path: Path, output_dir: Path, demo: bool) -> None:
    write_environment_yml(
        output_dir,
        env_name="clawbio-crispr-screen-triage",
        pip_deps=[],
    )
    write_portable_commands_sh(
        output_dir,
        repro_command(input_path, output_dir, demo),
        repo_root=_PROJECT_ROOT,
    )
    write_checksums(
        [
            output_dir / "report.md",
            output_dir / "result.json",
            output_dir / "tables" / "triaged_genes.csv",
            output_dir / "tables" / "guide_metrics.csv",
        ],
        output_dir,
        anchor=output_dir,
    )


def write_outputs(result: dict, input_path: Path, output_dir: Path, demo: bool) -> None:
    if output_dir.exists() and any(output_dir.iterdir()):
        print(f"WARNING: output directory already exists and files may be overwritten: {output_dir}", file=sys.stderr)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)
    (output_dir / "reproducibility").mkdir(exist_ok=True)
    _write_csv(
        output_dir / "tables" / "triaged_genes.csv",
        result["genes"],
        [
            "gene",
            "guide_count",
            "median_log2_fold_change",
            "essentiality",
            "druggability",
            "low_count_guides",
            "well_covered_guides",
            "priority_score",
            "priority",
            "priority_reason",
        ],
    )
    _write_csv(
        output_dir / "tables" / "guide_metrics.csv",
        result["guides"],
        [
            "guide_id",
            "gene",
            "control_count",
            "treatment_count",
            "log2_fold_change",
            "essentiality",
            "druggability",
            "low_count",
        ],
    )
    # allow_nan=False: a bare NaN or Infinity token is not JSON (RFC 8259) and
    # a strict parser rejects the whole file. The input checks in load_counts
    # keep one from reaching here; this is the backstop.
    (output_dir / "result.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    rows = [
        "# CRISPR Screen Triage Report",
        "",
        f"**Input**: `{input_path.name}`",
        f"**Mode**: {'Synthetic demo data' if demo else 'User-provided local data'}",
        f"**Guides scored**: {result['summary']['guide_count']}",
        f"**Genes scored**: {result['summary']['gene_count']}",
        "",
        "| Rank | Gene | Guides | Median log2FC | Essentiality | Druggability | Score | Priority | Reason |",
        "|---:|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for index, gene in enumerate(result["genes"], 1):
        reason = PRIORITY_REASONS.get(gene["priority_reason"], "")
        rows.append(
            f"| {index} | {gene['gene']} | {gene['guide_count']} | {gene['median_log2_fold_change']} | "
            f"{gene['essentiality']} | {gene['druggability']} | {gene['priority_score']} | "
            f"{gene['priority']} | {reason} |"
        )
    rows.extend(
        [
            "",
            "## Interpretation",
            "",
            "Top hits show replicated guide-level depletion plus user-supplied essentiality and druggability annotations.",
            "",
            (
                f"A gene is only called a hit when at least {MIN_WELL_COVERED_GUIDES} of its guides carry "
                f"{LOW_COUNT_READS:g} or more reads across both conditions. Genes below that keep their "
                "score and stay in the table, held at `watch` with the reason in the last column."
            ),
            "",
            f"**Genes held at watch for lack of evidence**: {result['summary']['withheld_gene_count']}",
            "",
            DISCLAIMER,
            "",
        ]
    )
    (output_dir / "report.md").write_text("\n".join(rows), encoding="utf-8")
    write_repro_bundle(input_path, output_dir, demo)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CRISPR Screen Triage")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("crispr_screen_triage_out"))
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args(argv)
    input_path = SKILL_DIR / "demo_screen_counts.csv" if args.demo else args.input
    if input_path is None:
        parser.error("--input is required unless --demo is used")
    try:
        result = triage_genes(load_counts(input_path))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    write_outputs(result, input_path, args.output, args.demo)
    print(f"CRISPR Screen Triage wrote {args.output / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
