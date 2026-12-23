#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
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
REQUIRED_COLUMNS = {
    "sample_id",
    "batch",
    "total_reads",
    "mapped_pct",
    "duplicate_pct",
    "mitochondrial_pct",
    "contamination_pct",
    "complexity_score",
}
NUMERIC_COLUMNS = REQUIRED_COLUMNS - {"sample_id", "batch"}
OPTIONAL_NUMERIC_COLUMNS = {"fingerprint_match_pct"}
OPTIONAL_TEXT_COLUMNS = {"expected_sex", "observed_sex"}

# What each metric can legitimately be. A value outside its range cannot be
# compared with a threshold, so it is refused rather than scored: percentages
# are percentages, the complexity score is a fraction, and a read count cannot
# be negative. `None` is an open upper bound.
METRIC_RANGES: dict[str, tuple[float, float | None]] = {
    "total_reads": (0.0, None),
    "mapped_pct": (0.0, 100.0),
    "duplicate_pct": (0.0, 100.0),
    "mitochondrial_pct": (0.0, 100.0),
    "contamination_pct": (0.0, 100.0),
    "complexity_score": (0.0, 1.0),
    "fingerprint_match_pct": (0.0, 100.0),
}

# Phi^-1(0.75): the median absolute deviation of a normal distribution is this
# multiple of its standard deviation. Used to floor the read-depth divisor; see
# _read_depth_scale.
NORMAL_MAD_PER_SIGMA = 0.6745


def load_metrics(path: Path) -> list[dict[str, str | float]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Input is missing required columns: {sorted(missing)}")
        rows: list[dict[str, str | float]] = []
        fieldnames = set(reader.fieldnames or [])
        seen: dict[str, int] = {}
        for index, raw in enumerate(reader, start=1):
            sample_id = raw["sample_id"]
            label = f"row {index} (sample {sample_id})"
            # Every output is keyed by sample_id alone -- the report table, the
            # flags CSV and the issue tally -- so a repeat makes all three
            # ambiguous and double-counts the sample.
            if sample_id in seen:
                raise ValueError(
                    f"{label}: sample_id {sample_id} already appears on row {seen[sample_id]}; "
                    "each sample must appear once"
                )
            seen[sample_id] = index
            row: dict[str, str | float] = {"sample_id": sample_id, "batch": raw["batch"]}
            for column in sorted(NUMERIC_COLUMNS):
                try:
                    row[column] = float(raw[column])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{label}: column {column} must be numeric") from exc
            for column in sorted(OPTIONAL_NUMERIC_COLUMNS & fieldnames):
                value = raw.get(column, "")
                if value != "":
                    try:
                        row[column] = float(value)
                    except (TypeError, ValueError) as exc:
                        raise ValueError(f"{label}: column {column} must be numeric") from exc
            for column in sorted(OPTIONAL_TEXT_COLUMNS & fieldnames):
                row[column] = raw.get(column, "")
            rows.append(row)
    if not rows:
        raise ValueError("Input contains no samples")
    return rows


def _validate_metrics(rows: list[dict[str, str | float]]) -> None:
    """Refuse any metric that cannot be compared with a threshold.

    `float("nan")` and `float("inf")` both parse, so the schema check in
    load_metrics lets them past. Every test in analyze_records is a comparison
    against a constant, and every comparison against NaN is false, so a NaN
    metric would be scored as if it had cleared every threshold. Rows are
    numbered from 1 as they appear after the header.
    """
    for index, row in enumerate(rows, start=1):
        label = f"row {index} (sample {row.get('sample_id', '')})"
        for column in sorted(METRIC_RANGES):
            if column not in row:
                continue
            low, high = METRIC_RANGES[column]
            value = float(row[column])
            if not math.isfinite(value):
                raise ValueError(f"{label}: column {column} must be a finite number, got {value}")
            if value < low:
                raise ValueError(f"{label}: column {column} must be at least {low:g}, got {value:g}")
            if high is not None and value > high:
                raise ValueError(f"{label}: column {column} must be at most {high:g}, got {value:g}")


def _median_abs_deviation(values: list[float]) -> float:
    median = statistics.median(values)
    return statistics.median([abs(value - median) for value in values])


def _read_depth_scale(values: list[float], median: float) -> float:
    """The divisor for the read-depth outlier score.

    The median absolute deviation of the read counts, floored at the deviation
    a pure counting process would show at the same depth.

    The floor is what makes the score mean anything on a uniform cohort. Over
    half a plate sequenced to one target routinely shares a read count, which
    makes the MAD exactly zero; dividing by it, or by the 1.0 this function
    used to substitute, turns the score into the raw read shortfall, so a
    sample three reads below a 10-million-read median scored 3.0 and was
    flagged as a batch shift.

    For a Poisson count with mean mu the standard deviation is sqrt(mu), and in
    the normal approximation the median absolute deviation is
    Phi^-1(0.75) * sigma. Sequencing yields are over-dispersed relative to
    Poisson, so 0.6745 * sqrt(median) is a lower bound on the spread a healthy
    cohort can show, which is what a floor should be: a cohort whose own MAD is
    larger keeps it, and a collapse to a fraction of the median is still many
    multiples of the floor.
    """
    return max(_median_abs_deviation(values), NORMAL_MAD_PER_SIGMA * math.sqrt(median))


def analyze_records(rows: list[dict[str, str | float]]) -> dict:
    _validate_metrics(rows)
    read_values = [float(row["total_reads"]) for row in rows]
    read_median = statistics.median(read_values)
    if read_median <= 0:
        raise ValueError(
            "cohort median total_reads is 0: read depth cannot be compared when "
            "half or more of the samples have no reads"
        )
    read_scale = _read_depth_scale(read_values, read_median)
    samples = []
    issue_counts: dict[str, int] = {}
    for row in rows:
        issues: list[str] = []
        expected_sex = str(row.get("expected_sex", "")).strip().lower()
        observed_sex = str(row.get("observed_sex", "")).strip().lower()
        if expected_sex and observed_sex and expected_sex not in {"unknown", "na"} and observed_sex not in {"unknown", "na"} and expected_sex != observed_sex:
            issues.append("sex_mismatch")
        if "fingerprint_match_pct" in row and float(row["fingerprint_match_pct"]) < 95.0:
            issues.append("identity_mismatch")
        if float(row["complexity_score"]) < 0.60 or float(row["duplicate_pct"]) > 35.0:
            issues.append("low_complexity")
        if float(row["contamination_pct"]) > 5.0:
            issues.append("contamination")
        z_like = (read_median - float(row["total_reads"])) / read_scale
        if z_like > 2.5 or float(row["mapped_pct"]) < 80.0 or float(row["mitochondrial_pct"]) > 15.0:
            issues.append("batch_shift")
        # Reported whenever the mapping rate is below its limit, not only when
        # nothing else was found: a sample that also has low complexity still
        # has a mapping problem, and the cohort tally has to count it. It is
        # appended last, so it is the dominant issue only when it is the only
        # one.
        if float(row["mapped_pct"]) < 90.0:
            issues.append("mapping_drop")
        dominant = issues[0] if issues else "none"
        for issue in issues:
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
        samples.append(
            {
                **row,
                "read_depth_delta_pct": round((float(row["total_reads"]) - read_median) / read_median * 100.0, 2),
                "issues": issues,
                "dominant_issue": dominant,
                "status": "flagged" if issues else "pass",
            }
        )
    flagged = [sample for sample in samples if sample["status"] == "flagged"]
    return {
        "skill": "sample-qc-triage",
        "summary": {
            "sample_count": len(samples),
            "flagged_count": len(flagged),
            "median_reads": read_median,
            "issue_counts": issue_counts,
        },
        "samples": samples,
        "disclaimer": DISCLAIMER,
    }


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "sample_id", "batch", "status", "dominant_issue", "expected_sex", "observed_sex",
        "fingerprint_match_pct", "total_reads", "mapped_pct", "duplicate_pct", "mitochondrial_pct",
        "contamination_pct", "complexity_score", "read_depth_delta_pct",
    ]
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
        script_path=Path("skills/sample-qc-triage/sample_qc_triage.py"),
        args=args,
        comment="Reproduce this sample-qc-triage run",
    )


def write_repro_bundle(input_path: Path, output_dir: Path, demo: bool) -> None:
    write_environment_yml(
        output_dir,
        env_name="clawbio-sample-qc-triage",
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
            output_dir / "tables" / "sample_flags.csv",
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
    _write_csv(output_dir / "tables" / "sample_flags.csv", result["samples"])
    (output_dir / "result.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    rows = [
        "# Sample QC Triage Report",
        "",
        f"**Input**: `{input_path.name}`",
        f"**Mode**: {'Synthetic demo data' if demo else 'User-provided local data'}",
        f"**Samples**: {result['summary']['sample_count']}",
        f"**Flagged samples**: {result['summary']['flagged_count']}",
        "",
        "| Sample | Batch | Status | Dominant issue | Sex check | Fingerprint % | Mapped % | Duplicate % | Contamination % |",
        "|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for sample in result["samples"]:
        sex_check = ""
        if sample.get("expected_sex") or sample.get("observed_sex"):
            sex_check = f"{sample.get('expected_sex', '')}->{sample.get('observed_sex', '')}"
        rows.append(
            f"| {sample['sample_id']} | {sample['batch']} | {sample['status']} | {sample['dominant_issue']} | "
            f"{sex_check} | {sample.get('fingerprint_match_pct', '')} | "
            f"{sample['mapped_pct']} | {sample['duplicate_pct']} | {sample['contamination_pct']} |"
        )
    rows.extend([
        "",
        "## Interpretation",
        "",
        "Flagged samples are candidates for local review. Identity and sex mismatch flags are operational QC signals, not forensic proof.",
        "",
        DISCLAIMER,
        "",
    ])
    (output_dir / "report.md").write_text("\n".join(rows), encoding="utf-8")
    write_repro_bundle(input_path, output_dir, demo)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sample QC Triage")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("sample_qc_triage_out"))
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args(argv)
    input_path = SKILL_DIR / "demo_qc_metrics.csv" if args.demo else args.input
    if input_path is None:
        parser.error("--input is required unless --demo is used")
    try:
        result = analyze_records(load_metrics(input_path))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    write_outputs(result, input_path, args.output, args.demo)
    print(f"Sample QC Triage wrote {args.output / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
