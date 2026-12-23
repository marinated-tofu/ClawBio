#!/usr/bin/env python3
"""Blood RNA-seq expression-outlier detection for rare-disease diagnostics.

Reproduces the diagnostic principle of the Genomics England NGRL paper
(medRxiv 2026.03.19.26348811): per-gene outlier scoring of case samples
against a control reference panel, filtered by a haploinsufficient
disease-gene panel.
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from clawbio.common.checksums import sha256_file
from clawbio.common.report import Dataset, skill_version, write_result_json
from clawbio.common.reproducibility import (
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
    ReproShell,
)
from clawbio.common.textio import write_text_lf_atomic


SKILL = "rare-disease-rnaseq"
VERSION = skill_version(__file__)
DEFAULT_Z_THRESHOLD = 3.0
# Operational floors for the control reference panel. RECOMMENDED_CONTROLS is this
# skill's documented input contract (SKILL.md: "typically n >= 50"); MIN_CONTROLS is the
# hard floor below which a MAD-based z is not a measurement at all: with a handful of
# controls the MAD is a near-zero jitter estimate, so an unchanged gene scores |z| in the
# tens (measured: three controls with identical TP53 counts gave z = -21.5). Neither is a
# published threshold; both are refusal guards, and --allow-small-panel overrides the floor.
MIN_CONTROLS = 10
RECOMMENDED_CONTROLS = 50
DEFAULT_SEED = 42
DEFAULT_PANEL = Path(__file__).parent / "data" / "disease_panel.csv"

DISCLAIMER = (
    "ClawBio is a research and educational tool. "
    "It is not a medical device and does not provide clinical diagnoses. "
    "Consult a healthcare professional before making any medical decisions."
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--counts", type=Path, help="Counts matrix (csv/tsv): genes x samples")
    p.add_argument("--cases", type=Path, help="File with one case sample ID per line")
    p.add_argument("--controls", type=Path, help="File with one control sample ID per line")
    p.add_argument("--panel", type=Path, default=DEFAULT_PANEL,
                   help="Disease-gene panel CSV (gene,mechanism,phenotype)")
    p.add_argument("--z-threshold", type=float, default=DEFAULT_Z_THRESHOLD,
                   help=f"|z| threshold for outlier call (default {DEFAULT_Z_THRESHOLD})")
    p.add_argument("--output", type=Path, default=Path("rdoutlier_report"))
    p.add_argument("--demo", action="store_true",
                   help="Generate synthetic data and run end-to-end")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--allow-small-panel", action="store_true",
                   help=f"run with fewer than {MIN_CONTROLS} controls; every z-score is then "
                        "labelled not interpretable in the report")
    return p.parse_args(argv)


def _sep_for(path: Path) -> str:
    return "\t" if path.suffix.lower() == ".tsv" else ","


def generate_demo(seed: int, output_dir: Path) -> tuple[Path, Path, Path]:
    """Synthetic blood RNA-seq: 100 controls + 2 cases with injected outliers.

    Case-001: FBN1 expression collapsed to ~10% of mean (Marfan-like LoF)
    Case-002: NF1 expression elevated 4x mean (atypical up-outlier)
    """
    rng = np.random.default_rng(seed)
    panel_df = pd.read_csv(DEFAULT_PANEL)
    panel_genes = panel_df["gene"].tolist()
    n_panel = len(panel_genes)
    n_background = 150
    background_genes = [f"BG{i:04d}" for i in range(n_background)]
    genes = panel_genes + background_genes
    n_genes = len(genes)
    n_controls = 100
    n_cases = 2
    control_ids = [f"CTRL-{i:03d}" for i in range(n_controls)]
    case_ids = ["CASE-001", "CASE-002"]
    samples = control_ids + case_ids

    # Per-gene mean expression (counts) drawn from a realistic blood-RNAseq
    # distribution: log-normal-ish, range ~50 to ~5000.
    gene_means = np.exp(rng.normal(loc=6.5, scale=1.0, size=n_genes))
    # Per-gene dispersion; negative-binomial-like noise
    counts = np.zeros((n_genes, len(samples)), dtype=int)
    for j, _ in enumerate(samples):
        # Per-sample size factor (library size variation)
        sf = rng.lognormal(mean=0.0, sigma=0.15)
        for i in range(n_genes):
            mu = gene_means[i] * sf
            # Use Poisson + extra noise as a stand-in for NB
            counts[i, j] = int(rng.poisson(mu) + rng.normal(0, mu * 0.10))
    counts = np.clip(counts, 0, None)

    # Inject outliers
    fbn1_idx = genes.index("FBN1")
    nf1_idx = genes.index("NF1")
    case1_col = samples.index("CASE-001")
    case2_col = samples.index("CASE-002")
    counts[fbn1_idx, case1_col] = int(gene_means[fbn1_idx] * 0.10)
    counts[nf1_idx, case2_col] = int(gene_means[nf1_idx] * 4.0)

    counts_df = pd.DataFrame(counts, index=genes, columns=samples)
    counts_df.index.name = "gene"

    output_dir.mkdir(parents=True, exist_ok=True)
    counts_path = output_dir / "demo_counts.csv"
    cases_path = output_dir / "demo_cases.txt"
    controls_path = output_dir / "demo_controls.txt"
    counts_df.to_csv(counts_path)
    cases_path.write_text("\n".join(case_ids) + "\n")
    controls_path.write_text("\n".join(control_ids) + "\n")
    return counts_path, cases_path, controls_path


def modified_z(x: float, median: float, mad: float) -> float | None:
    """Iglewicz & Hoaglin (1993) modified z-score: 0.6745 (x - median) / MAD.

    Returns None - not a number - when the statistic is undefined: a zero or missing
    MAD, or a missing value. NaN compares False against every threshold, so a NaN z
    would silently disappear from the results instead of being reported as unscored.
    """
    values = (x, median, mad)
    if any(value is None for value in values):
        return None
    x, median, mad = (float(v) for v in values)
    if not all(np.isfinite(v) for v in (x, median, mad)):
        return None
    if mad <= 0:
        return None
    z = 0.6745 * (x - median) / mad
    # A denormal MAD (for example 2e-313) overflows the division to +/-inf, which would
    # pass any threshold as a "confident" call. Found by a Hypothesis property.
    return z if np.isfinite(z) else None


def cpm_log2(counts: pd.DataFrame) -> pd.DataFrame:
    lib = counts.sum(axis=0).replace(0, 1)
    cpm = counts.divide(lib, axis=1) * 1e6
    return np.log2(cpm + 1.0)


def per_gene_robust_stats(expr: pd.DataFrame, control_ids: list[str]) -> pd.DataFrame:
    ctrl = expr[control_ids]
    median = ctrl.median(axis=1)
    # Median absolute deviation
    mad = (ctrl.subtract(median, axis=0)).abs().median(axis=1)
    return pd.DataFrame({"median": median, "mad": mad})


def call_outliers(
    expr: pd.DataFrame,
    case_ids: list[str],
    stats: pd.DataFrame,
    panel: pd.DataFrame,
    z_threshold: float,
) -> pd.DataFrame:
    panel_lookup = panel.set_index("gene")[["mechanism", "phenotype"]]
    rows = []
    # Modified z-score: 0.6745 * (x - median) / MAD. Genes whose MAD is zero or missing
    # cannot be scored; main() counts and names them instead of dropping them in silence.
    for gene in expr.index:
        m = stats.at[gene, "median"]
        d = stats.at[gene, "mad"]
        for case in case_ids:
            x = expr.at[gene, case]
            z = modified_z(x, m, d)
            if z is not None and abs(z) >= z_threshold:
                in_panel = gene in panel_lookup.index
                rows.append({
                    "case": case,
                    "gene": gene,
                    "z_score": round(float(z), 2),
                    "direction": "down" if z < 0 else "up",
                    "log2_cpm_case": round(float(x), 2),
                    "log2_cpm_control_median": round(float(m), 2),
                    "in_panel": in_panel,
                    "mechanism": panel_lookup.at[gene, "mechanism"] if in_panel else "",
                    "phenotype": panel_lookup.at[gene, "phenotype"] if in_panel else "",
                })
    columns = ["case", "gene", "z_score", "direction", "log2_cpm_case",
               "log2_cpm_control_median", "in_panel", "mechanism", "phenotype"]
    df = pd.DataFrame(rows, columns=columns)
    if df.empty:
        return df
    df = df.sort_values(["case", "in_panel", "z_score"],
                        key=lambda c: c.abs() if c.name == "z_score" else c,
                        ascending=[True, False, False])
    return df.reset_index(drop=True)


def plot_heatmap(
    expr: pd.DataFrame, case_ids: list[str], stats: pd.DataFrame,
    outliers: pd.DataFrame, output_path: Path, top_n: int = 20,
) -> None:
    if outliers.empty:
        # SKILL.md lists this figure unconditionally, so write a placeholder rather than
        # leave a promised output missing.
        fig, ax = plt.subplots(figsize=(4, 2))
        ax.axis("off")
        ax.text(0.5, 0.5, "No outliers above threshold", ha="center", va="center")
        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)
        return
    top_genes = outliers.head(top_n)["gene"].unique().tolist()
    z_matrix = []
    for gene in top_genes:
        m = stats.at[gene, "median"]
        d = stats.at[gene, "mad"] or 1.0
        row = [0.6745 * (expr.at[gene, c] - m) / d for c in case_ids]
        z_matrix.append(row)
    z_arr = np.array(z_matrix)
    fig, ax = plt.subplots(figsize=(max(4, 0.6 * len(case_ids)), max(4, 0.4 * len(top_genes))))
    vmax = max(3.0, np.nanmax(np.abs(z_arr)))
    im = ax.imshow(z_arr, aspect="auto", cmap="RdBu_r", vmin=-vmax, vmax=vmax)
    ax.set_xticks(range(len(case_ids)))
    ax.set_xticklabels(case_ids, rotation=45, ha="right")
    ax.set_yticks(range(len(top_genes)))
    ax.set_yticklabels(top_genes)
    ax.set_title("Per-case modified z-score (top outlier genes)")
    fig.colorbar(im, ax=ax, label="z-score")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def write_report(
    output_dir: Path, outliers: pd.DataFrame, case_ids: list[str],
    n_controls: int, n_genes_screened: int, z_threshold: float,
    unscored_genes: list[str] | None = None, not_assessed: int = 0,
    panel_sufficient: bool = True,
) -> None:
    lines = [
        "# Rare-Disease Blood RNA-seq Outlier Report",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Skill: `{SKILL}` v{VERSION}",
        "",
        "## Cohort summary",
        "",
        f"- Cases analysed: **{len(case_ids)}**",
        f"- Control reference panel: **{n_controls}** samples",
        f"- Genes screened: **{n_genes_screened}**",
        f"- Outlier threshold: **|z| >= {z_threshold}**",
        f"- Outlier events called: **{len(outliers)}**",
        f"- Genes that could not be scored (zero MAD): **{len(unscored_genes or [])}**",
        f"- Case gene cells not assessed (missing values): **{not_assessed}**",
        "",
        "## Per-case candidate diagnoses",
        "",
    ]
    if not panel_sufficient:
        lines += [
            "> **Control panel below the documented contract "
            f"(n = {n_controls}, contract n >= {RECOMMENDED_CONTROLS}).** With a small panel the "
            "MAD is a jitter estimate, so z-scores inflate and an unchanged gene can be flagged. "
            "The z-scores below are **not interpretable** as evidence for a candidate diagnosis; "
            "rebuild the control reference before using them.",
            "",
        ]
    if outliers.empty:
        lines.append("_No outliers above threshold._")
    else:
        for case in case_ids:
            sub = outliers[outliers["case"] == case]
            lines.append(f"### {case}")
            lines.append("")
            if sub.empty:
                lines.append("_No outliers above threshold._")
                lines.append("")
                continue
            in_panel = sub[sub["in_panel"]]
            off_panel = sub[~sub["in_panel"]]
            lines.append(f"- Total outlier genes: {len(sub)}")
            lines.append(f"- In disease panel: {len(in_panel)}")
            lines.append(f"- Off-panel (informational): {len(off_panel)}")
            lines.append("")
            if not in_panel.empty:
                lines.append("**Disease-panel outliers (clinical priority):**")
                lines.append("")
                lines.append("| Gene | Direction | z-score | Mechanism | Associated phenotype |")
                lines.append("|------|-----------|---------|-----------|----------------------|")
                for _, row in in_panel.iterrows():
                    lines.append(
                        f"| {row['gene']} | {row['direction']} | {row['z_score']} | "
                        f"{row['mechanism']} | {row['phenotype']} |"
                    )
                lines.append("")
                lines.append("**Suggested next step:** correlate flagged outlier(s) with phenotype, "
                             "review WGS variant calls in the same gene, present at MDT.")
                lines.append("")
    if unscored_genes:
        lines += [
            "## Genes that could not be screened",
            "",
            f"{len(unscored_genes)} gene(s) had zero MAD across the control panel (every control "
            "identical after normalisation), so no z-score exists for them. They were **not "
            "screened**: absence from the outlier table above says nothing about them.",
            "",
            "`" + "`, `".join(sorted(unscored_genes)[:40]) + "`"
            + (f" and {len(unscored_genes) - 40} more" if len(unscored_genes) > 40 else ""),
            "",
        ]
    if not_assessed:
        lines += [
            "## Not assessed",
            "",
            f"{not_assessed} case/gene cell(s) had no usable expression value (missing or "
            "non-finite after normalisation) and were **not assessed**. A missing value is not a "
            "normal result.",
            "",
        ]
    lines += [
        "## Method",
        "",
        "Per-gene robust outlier scoring on log2(CPM+1). For each gene, "
        "modified z-score = 0.6745 * (x - median) / MAD computed on the control "
        "reference panel. Outliers are events with |z| above threshold; clinical "
        "priority is given to genes in the dosage-sensitive disease panel.",
        "",
        "**Production swap:** clinical-grade calls use the DROP pipeline "
        "(gagneurlab/drop) with OUTRIDER (denoising autoencoder, NB-distributed) "
        "and FRASER2 (splicing outliers). The skill's I/O contract is unchanged.",
        "",
        "---",
        "",
        f"*{DISCLAIMER}*",
        "",
    ]
    (output_dir / "report.md").write_text("\n".join(lines))


def _quoted_path(path: Path) -> str:
    """A path for commands.sh: under $CLAWBIO_ROOT when inside the checkout, else absolute."""
    path = Path(path).expanduser().resolve()
    if path.is_relative_to(PROJECT_ROOT):
        return ReproShell(f'"$CLAWBIO_ROOT"/{shlex.quote(path.relative_to(PROJECT_ROOT).as_posix())}')
    return str(path)  # write_portable_commands_sh quotes it; quoting twice replays the quotes


def write_reproducibility(output_dir: Path, args: argparse.Namespace, demo: bool) -> None:
    """Write reproducibility/ with the shared helpers once every other output exists.

    inputs.json holds the SHA-256 of each input that lives outside the output
    directory (the panel, and for a real run the counts, cases and controls);
    checksums.sha256 covers everything the run wrote, relative to output_dir.
    """
    output_dir = Path(output_dir).resolve()
    repro = output_dir / "reproducibility"
    outputs = sorted(p for p in output_dir.rglob("*") if p.is_file() and repro not in p.parents)
    repro.mkdir(parents=True, exist_ok=True)

    sources = {} if demo else {"counts": args.counts, "cases": args.cases, "controls": args.controls}
    sources["panel"] = args.panel
    inputs = {name: {"file": Path(path).name, "sha256": sha256_file(Path(path))}
              for name, path in sources.items()}
    inputs_path = repro / "inputs.json"
    write_text_lf_atomic(inputs_path, json.dumps(inputs, indent=2) + "\n")

    replay: list[str | ReproPath] = ["--demo"] if demo else []
    if demo and args.seed != DEFAULT_SEED:
        replay += ["--seed", str(args.seed)]
    if not demo:
        replay += ["--counts", _quoted_path(args.counts), "--cases", _quoted_path(args.cases),
                   "--controls", _quoted_path(args.controls)]
    if Path(args.panel).resolve() != DEFAULT_PANEL.resolve():
        replay += ["--panel", _quoted_path(args.panel)]
    if args.z_threshold != DEFAULT_Z_THRESHOLD:
        replay += ["--z-threshold", repr(args.z_threshold)]
    replay += ["--output", ReproPath(output_dir, anchor="output_dir")]

    commands = write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/rare-disease-rnaseq/rare_disease_rnaseq.py"),
            args=replay,
            comment="Reproduce this rare-disease-rnaseq run",
        ),
        repo_root=PROJECT_ROOT,
    )
    environment = write_environment_yml(
        output_dir, env_name="clawbio-rare-disease-rnaseq", pip_deps=[],
        conda_deps=["pandas", "numpy", "matplotlib"],
    )
    write_checksums([*outputs, inputs_path, commands, environment], output_dir, anchor=output_dir)


def validate_counts(counts: pd.DataFrame, case_ids: list[str], control_ids: list[str],
                    allow_small_panel: bool) -> list[str]:
    """Reasons this run must not produce outlier calls. Empty list means the input is usable."""
    problems: list[str] = []

    duplicates = sorted({str(g) for g in counts.index[counts.index.duplicated()]})
    if duplicates:
        problems.append("duplicate gene rows in the counts matrix: "
                        + ", ".join(duplicates[:5])
                        + " - one row per gene symbol is required, because a duplicate makes "
                          "the per-gene statistics ambiguous")

    overlap = sorted(set(case_ids) & set(control_ids))
    if overlap:
        problems.append("sample(s) listed as both case and control: " + ", ".join(overlap[:5])
                        + " - a case in its own reference panel shrinks its own z-score")

    missing = [s for s in case_ids + control_ids if s not in counts.columns]
    if missing:
        problems.append("sample IDs not in counts matrix: " + ", ".join(map(str, missing[:5])))

    used = [c for c in dict.fromkeys(case_ids + control_ids) if c in counts.columns]
    if used:
        block = counts[used]
        non_numeric = block.apply(lambda col: pd.to_numeric(col, errors="coerce").isna() & col.notna())
        if non_numeric.to_numpy().any():
            where = [(str(g), str(s)) for g, s in zip(*non_numeric.to_numpy().nonzero())][:3]
            examples = ", ".join(f"{block.index[int(g)]}/{used[int(s)]}" for g, s in
                                 zip(*non_numeric.to_numpy().nonzero()))
            problems.append("counts must be numeric; non-numeric cells at " + examples.split(",")[0]
                            + (" and others" if len(where) > 1 else ""))
        numeric = block.apply(pd.to_numeric, errors="coerce")
        if (numeric < 0).to_numpy().any():
            problems.append("negative counts in the matrix - counts are non-negative integers")

    if len(control_ids) < MIN_CONTROLS and not allow_small_panel:
        problems.append(
            f"only {len(control_ids)} control sample(s): a MAD-based z-score needs at least "
            f"{MIN_CONTROLS} controls to be a measurement rather than jitter "
            f"(documented contract: n >= {RECOMMENDED_CONTROLS}). Re-run with "
            "--allow-small-panel to force it; every z is then labelled not interpretable")
    return problems


def main() -> int:
    args = parse_args()
    output_dir = args.output.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "figures").mkdir(exist_ok=True)
    (output_dir / "tables").mkdir(exist_ok=True)

    if args.demo:
        counts_path, cases_path, controls_path = generate_demo(args.seed, output_dir / "demo_data")
    else:
        if not (args.counts and args.cases and args.controls):
            print("ERROR: --counts, --cases and --controls required (or use --demo)",
                  file=sys.stderr)
            return 2
        counts_path, cases_path, controls_path = args.counts, args.cases, args.controls

    counts = pd.read_csv(counts_path, sep=_sep_for(counts_path), index_col=0)
    case_ids = [s.strip() for s in cases_path.read_text().splitlines() if s.strip()]
    control_ids = [s.strip() for s in controls_path.read_text().splitlines() if s.strip()]

    problems = validate_counts(counts, case_ids, control_ids, args.allow_small_panel)
    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        return 3

    panel_sufficient = len(control_ids) >= RECOMMENDED_CONTROLS
    if not panel_sufficient:
        print(f"WARNING: {len(control_ids)} control samples; the documented contract is "
              f"n >= {RECOMMENDED_CONTROLS}. z-scores from a small panel inflate and are "
              "labelled not interpretable in the report.", file=sys.stderr)

    counts = counts[[c for c in dict.fromkeys(control_ids + case_ids)]].apply(
        pd.to_numeric, errors="coerce")
    panel = pd.read_csv(args.panel)
    expr = cpm_log2(counts)
    stats = per_gene_robust_stats(expr, control_ids)
    outliers = call_outliers(expr, case_ids, stats, panel, args.z_threshold)

    # Genes and cells the method could not score, counted rather than dropped in silence.
    unscored = [str(g) for g in stats.index
                if not np.isfinite(stats.at[g, "mad"]) or stats.at[g, "mad"] <= 0]
    control_cells_missing = int(
        counts[control_ids].isna().to_numpy().sum()
    )
    not_assessed = int(sum(
        1 for gene in expr.index for case in case_ids
        if not np.isfinite(pd.to_numeric(expr.at[gene, case], errors="coerce"))
    ))

    outliers.to_csv(output_dir / "tables" / "outlier_calls.csv", index=False)
    stats.to_csv(output_dir / "tables" / "per_gene_stats.csv")

    plot_heatmap(expr, case_ids, stats, outliers,
                 output_dir / "figures" / "case_outlier_heatmap.png")

    write_report(output_dir, outliers, case_ids,
                 n_controls=len(control_ids),
                 n_genes_screened=int((stats["mad"] > 0).sum()),
                 z_threshold=args.z_threshold,
                 unscored_genes=unscored,
                 not_assessed=not_assessed,
                 panel_sufficient=panel_sufficient)

    checksum = sha256_file(counts_path)

    panel_outliers = outliers[outliers["in_panel"]] if not outliers.empty else outliers
    summary = {
        "cases": len(case_ids),
        "controls": len(control_ids),
        "control_panel_sufficient": bool(panel_sufficient),
        "recommended_controls": RECOMMENDED_CONTROLS,
        "genes_screened": int((stats["mad"] > 0).sum()),
        "genes_excluded_zero_mad": len(unscored),
        "gene_case_cells_not_assessed": not_assessed,
        "control_cells_missing": control_cells_missing,
        "z_threshold": args.z_threshold,
        "outlier_events": int(len(outliers)),
        "panel_outlier_events": int(len(panel_outliers)),
        "cases_with_panel_hit": int(panel_outliers["case"].nunique()) if not panel_outliers.empty else 0,
    }
    write_result_json(output_dir, SKILL, VERSION, summary,
                      data={"outliers": outliers.to_dict(orient="records"),
                            "genes_excluded_zero_mad": sorted(unscored)},
                      input_checksum=checksum,
                      datasets=[Dataset("file://skills/rare-disease-rnaseq",
                                        "data/disease_panel.csv", VERSION)],
                      status="ok" if panel_sufficient else "warning",
                      ok=True)
    write_reproducibility(output_dir, args, demo=args.demo)

    print(json.dumps(summary, indent=2))
    print(f"\nReport: {output_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
