#!/usr/bin/env python3
"""Organ Aging Studio — interactive Goeminne proteomic clock with protein filters.

Wraps the published organAging coefficients (protein NPX × weight + intercept).
Designed for demos, web UIs, and hackathon show-and-tell.
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

_SKILL_DIR = Path(__file__).resolve().parent
_CLAWBIO_ROOT = _SKILL_DIR.parent.parent
_PROTEOMICS_CLOCK_DIR = _SKILL_DIR.parent / "proteomics-clock"

for _path in (_CLAWBIO_ROOT, _PROTEOMICS_CLOCK_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

from proteomics_clock import (  # noqa: E402
    DISCLAIMER,
    CITATION,
    assess_input_npx_scale,
    download_coefficients,
    is_synthetic_demo,
    load_input,
    mortality_to_years,
    parse_organ_list,
    validate_proteins,
)

DEMO_ORGANS = ["Heart", "Brain", "Liver", "Immune", "Organismal"]
DEMO_DATA = _PROTEOMICS_CLOCK_DIR / "data" / "demo_olink_npx.csv.gz"


def filter_protein_coefs(
    protein_coefs: dict[str, float],
    available_columns: set[str],
    *,
    top_n: int | None = None,
    min_abs_coef: float = 0.0,
) -> dict[str, float]:
    """Keep coefficients for proteins present in the sample, ranked by |coef|."""
    filtered = {
        protein: coef
        for protein, coef in protein_coefs.items()
        if protein in available_columns and abs(coef) >= min_abs_coef
    }
    if top_n is not None and top_n > 0:
        ranked = sorted(filtered.items(), key=lambda item: abs(item[1]), reverse=True)
        filtered = dict(ranked[:top_n])
    return filtered


def compute_organ_age(
    row: pd.Series,
    coefs: dict[str, float],
    *,
    generation: str,
    top_n: int | None = None,
    min_abs_coef: float = 0.0,
) -> dict[str, Any]:
    """Return predicted age plus per-protein contribution breakdown."""
    intercept = coefs.get("Intercept", 0.0) if generation == "gen1" else 0.0
    protein_coefs = {k: v for k, v in coefs.items() if k != "Intercept"}
    # A protein with no value or no weight says nothing about this sample.
    available = {
        str(name) for name in row.index
        if name in protein_coefs and protein_coefs[name] != 0 and not pd.isna(row[name])
    }
    active = filter_protein_coefs(
        protein_coefs, available, top_n=top_n, min_abs_coef=min_abs_coef
    )

    contributions: list[dict[str, Any]] = []
    total = float(intercept)
    for protein, coef in sorted(active.items(), key=lambda item: abs(item[1]), reverse=True):
        npx = float(row[protein])
        contrib = npx * coef
        total += contrib
        contributions.append(
            {
                "protein": protein,
                "npx": round(npx, 4),
                "coefficient": round(coef, 6),
                "contribution": round(contrib, 4),
            }
        )

    # With no protein the sum is the intercept, about 57 years for everyone. That is not a prediction.
    predicted = total if contributions else None
    if predicted is not None and generation == "gen2":
        predicted = float(mortality_to_years(np.array([total]))[0])

    chrono = row.get("age")
    chrono_age = float(chrono) if chrono is not None and not pd.isna(chrono) else None
    delta = round(predicted - chrono_age, 2) if None not in (predicted, chrono_age) else None

    return {
        "predicted_age_years": round(predicted, 2) if predicted is not None else None,
        "chronological_age_years": chrono_age,
        "age_delta_years": delta,
        "raw_delta_years": delta,
        # The intercept is the training-cohort mean, and it used to be published here even for an
        # organ with no prediction, where it is the only age-shaped number in the block: eval
        # replies added it to the chronological age and announced a liver "about 9 years older".
        # It is kept only where it is part of a real prediction.
        **({"intercept": round(intercept, 4)} if contributions
           else {"intercept_withheld": (
               "The model intercept is the training-cohort mean, not this person's age. It is left "
               "out because no protein of this model was measured, so there is nothing to add it to."
           )}),
        "n_proteins_used": len(contributions),
        "n_proteins_available": len(available),
        "n_proteins_in_model": sum(coef != 0 for coef in protein_coefs.values()),
        "is_partial_prediction": len(active) < sum(coef != 0 for coef in protein_coefs.values()),
        "contribution_unit": "years" if generation == "gen1" else "log hazard",
        "contributions": contributions,
    }


def run_studio(
    *,
    input_path: Path,
    output_dir: Path,
    organs: list[str],
    generation: str = "gen1",
    fold: int = 1,
    sample_id: str | None = None,
    top_n: int | None = None,
    min_abs_coef: float = 0.0,
    demo: bool = False,
) -> dict[str, Any]:
    if top_n is not None and top_n < 1:
        raise ValueError("--top-n must be 1 or more; leave it out to use the full model")
    if not min_abs_coef >= 0:
        raise ValueError("--min-abs-coef must be 0 or more")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory '{output_dir}' is not empty; choose a new --output path")
    df = load_input(input_path)
    if df.empty:
        raise ValueError("Input data is empty")
    if "sample_id" not in df.columns:
        df = df.copy()
        df.insert(0, "sample_id", [f"sample_{i}" for i in range(len(df))])

    # The scale is a property of the whole table, so check it before taking one sample.
    input_warnings = assess_input_npx_scale(df)
    if sample_id is not None:
        subset = df[df["sample_id"].astype(str) == str(sample_id)]
        if subset.empty:
            raise ValueError(f"sample_id '{sample_id}' not found in input")
        df = subset

    coefficients = download_coefficients(organs, generation, fold)
    validate_proteins(df, coefficients)
    output_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, Any] = {
        "input": input_path.name,
        "synthetic_demo": is_synthetic_demo(input_path),
        "generation": generation,
        "fold": fold,
        "organs": organs,
        "filters": {"top_n": top_n, "min_abs_coef": min_abs_coef},
        "input_sanity_warnings": input_warnings,
        "samples": [],
    }

    tables_dir = output_dir / "tables"
    tables_dir.mkdir(exist_ok=True)
    all_contributions: list[pd.DataFrame] = []
    no_prediction: list[tuple[str, str, str]] = []

    for _, row in df.iterrows():
        sid = str(row["sample_id"])
        sample_result: dict[str, Any] = {"sample_id": sid, "organs": {}}
        for organ in organs:
            key = f"{organ}_{generation}"
            coefs = coefficients.get(key)
            if coefs is None:
                continue
            organ_result = compute_organ_age(
                row,
                coefs,
                generation=generation,
                top_n=top_n,
                min_abs_coef=min_abs_coef,
            )
            organ_result["organ"] = organ
            # "is_partial_prediction: true" with a null age reads as "we have most of it" when in
            # fact there is nothing. Say which of the three it is, in words.
            if organ_result.get("predicted_age_years") is None:
                organ_result["prediction_status"] = "none"
                organ_result["why_no_prediction"] = (
                    f"none of the {organ_result['n_proteins_in_model']} proteins of the {organ} "
                    f"{generation} model are in this file, so no {organ.lower()} age can be given"
                    if not organ_result["n_proteins_used"] else
                    f"the {organ} {generation} model's measured proteins all carry weight 0, so the "
                    "weighted sum carries no information"
                )
                no_prediction.append((sid, organ, organ_result["why_no_prediction"]))
            elif organ_result.get("is_partial_prediction"):
                organ_result["prediction_status"] = "partial"
            else:
                organ_result["prediction_status"] = "full"
            sample_result["organs"][organ] = organ_result

            contrib_df = pd.DataFrame(organ_result["contributions"])
            if not contrib_df.empty:
                contrib_df.insert(0, "organ", organ)
                contrib_df.insert(0, "sample_id", sid)
                contrib_df["unit"] = organ_result["contribution_unit"]
                all_contributions.append(contrib_df)

        results["samples"].append(sample_result)

    if all_contributions:
        pd.concat(all_contributions, ignore_index=True).to_csv(
            tables_dir / "protein_contributions.csv", index=False
        )

    results["organs_without_a_prediction"] = [
        {"sample_id": sid, "organ": organ, "why": why} for sid, organ, why in no_prediction
    ]
    if no_prediction:
        organs_named = sorted({organ for _, organ, _ in no_prediction})
        results["warnings"] = [
            f"No age was computed for {', '.join(organs_named)}: "
            + "; ".join(sorted({why for _, _, why in no_prediction}))
        ]
        for line in results["warnings"]:
            print(f"  ! {line}")

    (output_dir / "result.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    report = build_report(results)
    (output_dir / "report.md").write_text(report, encoding="utf-8")

    args: list[Any] = ["--demo"] if demo else ["--input", ReproPath(input_path, anchor="auto")]
    args += [
        "--output", ReproPath(output_dir / "replay", anchor="output_dir"),
        "--organs", ",".join(organs),
        "--generation", generation,
        "--fold", str(fold),
        "--min-abs-coef", str(min_abs_coef),
    ]
    if sample_id is not None:
        args += ["--sample-id", shlex.quote(str(sample_id))]
    if top_n is not None:
        args += ["--top-n", str(top_n)]
    write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/organ-aging-studio/organ_aging_studio.py"),
            args=args,
            comment="Replay this ClawBio organ-aging-studio run",
        ),
        repo_root=_CLAWBIO_ROOT,
    )
    env_path = write_environment_yml(
        output_dir,
        "clawbio-organ-aging-studio",
        pip_deps=["pandas>=2.0", "numpy>=1.24", "requests>=2.28", "matplotlib"],
    )
    write_checksums(
        [
            output_dir / "report.md",
            output_dir / "result.json",
            tables_dir / "protein_contributions.csv",
            env_path,
        ],
        output_dir,
        anchor=output_dir,
    )

    return results


def _driver_table(sample: dict[str, Any], limit: int = 5) -> list[str]:
    """The proteins that move each organ's prediction most, largest effect first."""
    rows = []
    for organ, data in sample["organs"].items():
        ranked = sorted(data["contributions"], key=lambda item: abs(item["contribution"]), reverse=True)
        for item in ranked[:limit]:
            rows.append(
                f"| {organ} | {item['protein']} | {item['npx']:.2f} | {item['coefficient']:+.4f} | "
                f"{item['contribution']:+.2f} {data['contribution_unit']} |"
            )
    if not rows:
        return []
    return [
        f"Largest contributions (up to {limit} per organ; all are in `tables/protein_contributions.csv`):",
        "",
        "| Organ | Protein | NPX | Coefficient | Contribution |",
        "|-------|---------|-----|-------------|--------------|",
        *rows,
        "",
    ]


def build_report(results: dict[str, Any]) -> str:
    filters = results.get("filters", {})
    filters_active = bool(filters.get("top_n") or (filters.get("min_abs_coef") or 0.0) > 0)
    input_warnings = results.get("input_sanity_warnings", [])
    lines = [
        "# Organ Aging Studio Report",
        "",
        f"**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"**Model**: Goeminne et al. (2025) organ-specific proteomic clocks",
        f"**Generation**: {results['generation']}",
        "",
        CITATION,
        "",
        "## Summary",
        "",
    ]

    if filters_active:
        lines.extend(
            [
                "> Interpretation note: `--top-n` and/or `--min-abs-coef` were used, so these are filtered partial-model predictions rather than the validated full published clock.",
                "",
            ]
        )

    if results.get("synthetic_demo"):
        lines.extend(["> Synthetic demo: the input is random numbers, so these ages mean nothing biologically.", ""])

    for sample in results["samples"]:
        sid = sample["sample_id"]
        lines.append(f"### Sample `{sid}`")
        lines.append("")
        lines.append("| Organ | Predicted age | Chronological | Raw delta | Proteins used |")
        lines.append("|-------|---------------|---------------|-----------|---------------|")
        for organ, data in sample["organs"].items():
            chrono = data["chronological_age_years"]
            chrono_s = f"{chrono:.1f}" if chrono is not None else "—"
            delta = data["age_delta_years"]
            delta_s = f"{delta:+.1f}" if delta is not None else "—"
            age = data["predicted_age_years"]
            age_s = f"{age:.1f}" if age is not None else "no prediction"
            if age is not None and data["n_proteins_available"] * 2 < data["n_proteins_in_model"]:
                age_s += " (unreliable: most of the clock is unmeasured)"
            lines.append(
                f"| {organ} | {age_s} | {chrono_s} | {delta_s} | "
                f"{data['n_proteins_used']}/{data['n_proteins_in_model']} |"
            )
        lines.append("")
        missing = [organ for organ, data in sample["organs"].items()
                   if data["predicted_age_years"] is None]
        if missing:
            lines.append(
                f"No age exists for {', '.join(missing)} in this sample: none of the proteins that "
                "carry weight in those models was measured. Do not use the model intercept, the "
                "coefficient file or another organ's age as a stand-in, and do not say whether those "
                "organs are older or younger than the person: there is no number to compare."
            )
            lines.append("")
        lines.extend(_driver_table(sample))

    lines.extend(
        [
            "## Input Sanity",
            "",
        ]
    )

    if input_warnings:
        lines.extend([f"- {warning}" for warning in input_warnings])
    else:
        lines.append("- No obvious unit issues detected.")

    formula = ["predicted_age = intercept + Σ (protein_NPX × coefficient)"]
    if results["generation"] == "gen2":
        formula = [
            "log_hazard = Σ (protein_NPX × coefficient)",
            "predicted_age = 57.29 + log_hazard / 0.0898",
        ]
    lines.extend(
        [
            "",
            "## How prediction works",
            "",
            "```",
            *formula,
            "```",
            "",
            "\"Proteins used\" counts proteins with a value and a nonzero weight, out of all with a nonzero "
            "weight. An organ with none has no prediction. The fewer are used, the more the result is just the "
            "training mean of about 57 years.",
            "",
            "Coefficients are downloaded from the pinned [organAging](https://github.com/ludgergoeminne/organAging) repository.",
            "Delta values are the raw predicted-minus-chronological gap, not age-residualised acceleration.",
            "",
            DISCLAIMER,
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Organ Aging Studio — proteomic clock with protein-level breakdown"
    )
    parser.add_argument("--input", help="Olink NPX table (.csv/.tsv/.gz)")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument(
        "--organs",
        default=",".join(DEMO_ORGANS),
        help=f"Comma-separated organs (default: {','.join(DEMO_ORGANS)})",
    )
    parser.add_argument(
        "--generation",
        default="gen1",
        choices=["gen1", "gen2"],
        help="gen1 = chronological age; gen2 = mortality hazard → years",
    )
    parser.add_argument("--fold", type=int, default=1, help="CV fold 1-5")
    parser.add_argument("--sample-id", help="Analyse one sample only")
    parser.add_argument(
        "--top-n",
        type=int,
        help="Use only the top N proteins by |coefficient| (among those in the sample)",
    )
    parser.add_argument(
        "--min-abs-coef",
        type=float,
        default=0.0,
        help="Drop proteins with |coefficient| below this threshold",
    )
    parser.add_argument("--demo", action="store_true", help="Use bundled Olink demo data")
    return parser


def main() -> None:
    # Redirected stdout and stderr use the locale encoding (for example cp1252
    # on Windows, or ASCII in the C locale), which has no ✓ or →. Keep that
    # encoding, but escape what it cannot represent instead of failing after
    # the outputs are written.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    parser = build_parser()
    args = parser.parse_args()
    if not args.demo and not args.input:
        parser.error("Provide --input or use --demo")
    input_path = DEMO_DATA if args.demo else Path(args.input)

    if args.demo and args.input:
        parser.error("--demo uses the bundled synthetic data; do not combine it with --input")
    try:
        result = _run(args, input_path)
    except (ValueError, RuntimeError, OSError) as exc:
        sys.exit(f"ERROR: {exc}")
    n_samples = len(result["samples"])
    print(f"✓ Organ Aging Studio complete — {n_samples} sample(s) → {args.output}")


def _run(args: argparse.Namespace, input_path: Path) -> dict[str, Any]:
    organs = parse_organ_list(args.organs)
    return run_studio(
        input_path=input_path,
        output_dir=Path(args.output),
        organs=organs,
        generation=args.generation,
        fold=args.fold,
        sample_id=args.sample_id,
        top_n=args.top_n,
        min_abs_coef=args.min_abs_coef,
        demo=args.demo,
    )


if __name__ == "__main__":
    main()
