import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from inline_snapshot import snapshot

from clawbio.common import demo_runner

sys.path.insert(0, str(Path(__file__).parent.parent))

SKILL_DIR = Path(__file__).resolve().parent.parent
DEMO_FIXTURE = SKILL_DIR.parent / "proteomics-clock" / "data" / "demo_olink_npx.csv.gz"
FORMULA = "predicted_age = intercept + Σ (protein_NPX × coefficient)"

# Runs the script named by the next argument as __main__, with EncodingWarning
# raised for that script and for the clawbio package.
_RUN_WITH_ENCODING_WARNINGS_AS_ERRORS = """
import runpy, sys, warnings
warnings.filterwarnings(
    "error", category=EncodingWarning, module="(__main__|clawbio)([.]|$)"
)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def _run_demo_cli(out_dir, *python_options, env=None):
    return subprocess.run(
        [
            sys.executable,
            *python_options,
            str(SKILL_DIR / "organ_aging_studio.py"),
            "--demo",
            "--output",
            str(out_dir),
            "--organs",
            "Heart",
            "--sample-id",
            "DEMO_000",
        ],
        capture_output=True,
        text=True,
        timeout=180,
        env=env,
    )


def test_filter_protein_coefs_top_n():
    from organ_aging_studio import filter_protein_coefs

    coefs = {"A": 3.0, "B": 1.0, "C": 2.0}
    out = filter_protein_coefs(coefs, {"A", "B", "C"}, top_n=2)
    assert set(out) == {"A", "C"}


def test_compute_organ_age_gen1():
    from organ_aging_studio import compute_organ_age

    row = pd.Series({"ProteinA": 2.0, "ProteinB": 1.0, "age": 50.0})
    coefs = {"Intercept": 10.0, "ProteinA": 2.0, "ProteinB": 0.5}
    result = compute_organ_age(row, coefs, generation="gen1", top_n=10)
    # 10 + 2*2 + 0.5*1 = 14.5
    assert result["predicted_age_years"] == 14.5
    assert result["age_delta_years"] == -35.5
    assert len(result["contributions"]) == 2


def test_run_studio_demo(tmp_path):
    from organ_aging_studio import run_studio

    out_dir = tmp_path / "studio"
    result = run_studio(
        input_path=DEMO_FIXTURE,
        output_dir=out_dir,
        organs=["Heart", "Brain"],
        generation="gen1",
        sample_id="DEMO_000",
        top_n=5,
    )
    assert len(result["samples"]) == 1
    assert (out_dir / "report.md").exists()
    assert (out_dir / "result.json").exists()
    assert (out_dir / "tables" / "protein_contributions.csv").exists()

    payload = json.loads((out_dir / "result.json").read_text(encoding="utf-8"))
    assert payload["samples"][0]["organs"]["Heart"]["predicted_age_years"] > 0

    report_text = (out_dir / "report.md").read_text(encoding="utf-8")
    assert "filtered partial-model predictions" in report_text
    assert "Raw delta" in report_text
    assert "Input Sanity" in report_text


def test_cli_demo_smoke(tmp_path):
    out_dir = tmp_path / "cli_out"
    script = SKILL_DIR / "organ_aging_studio.py"
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--demo",
            "--output",
            str(out_dir),
            "--organs",
            "Heart,Brain",
            "--sample-id",
            "DEMO_000",
            "--top-n",
            "3",
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr
    assert (out_dir / "report.md").exists()
    assert "Organ Aging Studio complete" in proc.stdout


def test_demo_writes_verifiable_reproducibility_bundle(tmp_path):
    import hashlib

    out_dir = tmp_path / "repro_out"
    proc = subprocess.run(
        [
            sys.executable,
            str(SKILL_DIR / "organ_aging_studio.py"),
            "--demo",
            "--output",
            str(out_dir),
            "--organs",
            "Heart",
            "--sample-id",
            "DEMO_000",
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr

    repro = out_dir / "reproducibility"
    for name in ("commands.sh", "environment.yml", "checksums.sha256"):
        assert (repro / name).is_file(), name
    assert not (out_dir / "commands.sh").exists()

    commands = (repro / "commands.sh").read_text(encoding="utf-8")
    assert '"$CLAWBIO_ROOT/skills/organ-aging-studio/organ_aging_studio.py"' in commands
    assert "--demo" in commands
    assert str(SKILL_DIR) not in commands

    lines = (repro / "checksums.sha256").read_text(encoding="utf-8").splitlines()
    labels = {line.split("  ", 1)[1] for line in lines}
    assert {"report.md", "result.json", "reproducibility/environment.yml"} <= labels
    for line in lines:
        digest, label = line.split("  ", 1)
        target = out_dir / label
        assert target.resolve().is_relative_to(out_dir.resolve()), label
        assert hashlib.sha256(target.read_bytes()).hexdigest() == digest, label


def test_cli_demo_does_not_depend_on_locale_encoding(tmp_path):
    # With locale coercion and UTF-8 mode off, the C locale gives Python an
    # ASCII locale encoding on Linux and macOS. Windows ignores LC_ALL and uses
    # its ANSI code page, such as cp1252. Neither can encode Σ or ✓.
    env = {**os.environ, "LC_ALL": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"}
    env.pop("PYTHONIOENCODING", None)
    out_dir = tmp_path / "out"
    proc = _run_demo_cli(out_dir, env=env)
    assert proc.returncode == 0, proc.stderr
    assert FORMULA in (out_dir / "report.md").read_text(encoding="utf-8")
    assert "Organ Aging Studio complete" in proc.stdout


def test_cli_demo_names_the_encoding_of_its_text_files(tmp_path):
    # -X warn_default_encoding flags every text open that falls back to the
    # locale encoding. The runner turns the ones in this script and in the
    # clawbio code it calls, such as the reproducibility bundle writers, into
    # errors; other modules only print theirs. -W cannot do this, because its
    # module field must name one module exactly.
    proc = _run_demo_cli(
        tmp_path / "out",
        "-X",
        "warn_default_encoding",
        "-c",
        _RUN_WITH_ENCODING_WARNINGS_AS_ERRORS,
    )
    assert proc.returncode == 0, proc.stderr


def test_cli_requires_input_or_demo(tmp_path):
    script = SKILL_DIR / "organ_aging_studio.py"
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--output",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode != 0
    assert "Provide --input or use --demo" in proc.stderr


# ── Demo output snapshot ──────────────────────────────────────────────────────
# Fails when a code change alters any demo number. If the change is intended,
# run `pytest skills/organ-aging-studio/tests --inline-snapshot=fix`; it rewrites the
# snapshot() values below, and the PR diff shows which numbers moved.

@pytest.mark.demo_snapshot
def test_demo_output_matches_snapshot(tmp_path):
    assert demo_runner.demo_outputs("organ-aging-studio", tmp_path) == snapshot({'report.md': """\
# Organ Aging Studio Report

**Generated**: <TIMESTAMP> UTC
**Model**: Goeminne et al. (2025) organ-specific proteomic clocks
**Generation**: gen1

Goeminne LJE, Vladimirova A, Eames A, Tyshkovskiy A, Argentieri MA, Ying K, Moqri M, Gladyshev VN (2025). Plasma protein-based organ-specific aging and mortality models unveil diseases as accelerated aging of organismal systems. Cell Metabolism 37(1):205-222.e6. DOI: 10.1016/j.cmet.2024.10.005

## Summary

> Synthetic demo: the input is random numbers, so these ages mean nothing biologically.

### Sample `DEMO_000`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 67.5 | 66.0 | +1.5 | 7/7 |
| Brain | 41.8 (unreliable: most of the clock is unmeasured) | 66.0 | -24.2 | 10/118 |
| Liver | no prediction | 66.0 | — | 0/79 |
| Immune | no prediction | 66.0 | — | 0/123 |
| Organismal | no prediction | 66.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.10 | +2.2797 | +4.79 years |
| Heart | NPPB | 3.39 | +1.1808 | +4.00 years |
| Heart | MYL4 | 3.54 | +0.4579 | +1.62 years |
| Heart | NMRK2 | 2.21 | -0.6650 | -1.47 years |
| Heart | TNNI3 | 3.78 | +0.3192 | +1.21 years |
| Brain | BCAN | 3.39 | -5.1565 | -17.48 years |
| Brain | ADAM22 | 3.15 | +1.2619 | +3.97 years |
| Brain | ADCYAP1R1 | 4.43 | -0.4149 | -1.84 years |
| Brain | ANGPTL7 | 4.59 | +0.3158 | +1.45 years |
| Brain | AMBN | 3.18 | -0.4520 | -1.44 years |

### Sample `DEMO_001`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 66.3 | 58.0 | +8.3 | 7/7 |
| Brain | 49.3 (unreliable: most of the clock is unmeasured) | 58.0 | -8.7 | 10/118 |
| Liver | no prediction | 58.0 | — | 0/79 |
| Immune | no prediction | 58.0 | — | 0/123 |
| Organismal | no prediction | 58.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.56 | +2.2797 | +5.84 years |
| Heart | NPPB | 2.89 | +1.1808 | +3.41 years |
| Heart | NMRK2 | 3.77 | -0.6650 | -2.51 years |
| Heart | TNNI3 | 3.44 | +0.3192 | +1.10 years |
| Heart | MYL4 | 2.03 | +0.4579 | +0.93 years |
| Brain | BCAN | 1.64 | -5.1565 | -8.48 years |
| Brain | ADAM22 | 1.84 | +1.2619 | +2.32 years |
| Brain | AMBN | 3.77 | -0.4520 | -1.71 years |
| Brain | ABCA2 | 2.68 | +0.6054 | +1.62 years |
| Brain | ATP1B2 | 4.32 | -0.2163 | -0.93 years |

### Sample `DEMO_002`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 62.6 | 68.0 | -5.4 | 7/7 |
| Brain | 39.9 (unreliable: most of the clock is unmeasured) | 68.0 | -28.1 | 10/118 |
| Liver | no prediction | 68.0 | — | 0/79 |
| Immune | no prediction | 68.0 | — | 0/123 |
| Organismal | no prediction | 68.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.10 | +2.2797 | +4.78 years |
| Heart | NMRK2 | 3.15 | -0.6650 | -2.09 years |
| Heart | MYL4 | 3.54 | +0.4579 | +1.62 years |
| Heart | TNNI3 | 3.38 | +0.3192 | +1.08 years |
| Heart | ITGB1BP2 | 3.49 | -0.0909 | -0.32 years |
| Brain | BCAN | 3.96 | -5.1565 | -20.41 years |
| Brain | ADAM22 | 3.04 | +1.2619 | +3.83 years |
| Brain | ABCA2 | 3.47 | +0.6054 | +2.10 years |
| Brain | AMBN | 4.07 | -0.4520 | -1.84 years |
| Brain | ADCYAP1R1 | 1.65 | -0.4149 | -0.69 years |

### Sample `DEMO_003`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 74.7 | 78.0 | -3.3 | 7/7 |
| Brain | 58.2 (unreliable: most of the clock is unmeasured) | 78.0 | -19.8 | 10/118 |
| Liver | no prediction | 78.0 | — | 0/79 |
| Immune | no prediction | 78.0 | — | 0/123 |
| Organismal | no prediction | 78.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 5.78 | +2.2797 | +13.17 years |
| Heart | NPPB | 2.96 | +1.1808 | +3.50 years |
| Heart | NMRK2 | 4.45 | -0.6650 | -2.96 years |
| Heart | MYL4 | 5.31 | +0.4579 | +2.43 years |
| Heart | TNNI3 | 3.52 | +0.3192 | +1.12 years |
| Brain | ADAM22 | 3.75 | +1.2619 | +4.73 years |
| Brain | ABCA2 | 5.21 | +0.6054 | +3.16 years |
| Brain | BCAN | 0.51 | -5.1565 | -2.62 years |
| Brain | ADCYAP1R1 | 3.74 | -0.4149 | -1.55 years |
| Brain | ATP1B2 | 5.22 | -0.2163 | -1.13 years |

### Sample `DEMO_004`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 68.4 | 57.0 | +11.4 | 7/7 |
| Brain | 50.5 (unreliable: most of the clock is unmeasured) | 57.0 | -6.5 | 10/118 |
| Liver | no prediction | 57.0 | — | 0/79 |
| Immune | no prediction | 57.0 | — | 0/123 |
| Organismal | no prediction | 57.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.98 | +2.2797 | +6.79 years |
| Heart | NPPB | 3.09 | +1.1808 | +3.65 years |
| Heart | MYL4 | 2.95 | +0.4579 | +1.35 years |
| Heart | NMRK2 | 1.95 | -0.6650 | -1.29 years |
| Heart | TNNI3 | 1.98 | +0.3192 | +0.63 years |
| Brain | BCAN | 2.90 | -5.1565 | -14.96 years |
| Brain | ADAM22 | 5.18 | +1.2619 | +6.53 years |
| Brain | ABCA2 | 4.29 | +0.6054 | +2.59 years |
| Brain | ANGPTL7 | 2.60 | +0.3158 | +0.82 years |
| Brain | ATP1B2 | 3.12 | -0.2163 | -0.67 years |

### Sample `DEMO_005`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 70.3 | 57.0 | +13.3 | 7/7 |
| Brain | 55.1 (unreliable: most of the clock is unmeasured) | 57.0 | -1.9 | 10/118 |
| Liver | no prediction | 57.0 | — | 0/79 |
| Immune | no prediction | 57.0 | — | 0/123 |
| Organismal | no prediction | 57.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | NPPB | 6.70 | +1.1808 | +7.91 years |
| Heart | BMP10 | 1.41 | +2.2797 | +3.22 years |
| Heart | MYL4 | 5.35 | +0.4579 | +2.45 years |
| Heart | NMRK2 | 2.51 | -0.6650 | -1.67 years |
| Heart | TNNI3 | 3.35 | +0.3192 | +1.07 years |
| Brain | BCAN | 1.18 | -5.1565 | -6.10 years |
| Brain | ADAM22 | 4.44 | +1.2619 | +5.60 years |
| Brain | ADCYAP1R1 | 5.75 | -0.4149 | -2.38 years |
| Brain | AMBN | 4.92 | -0.4520 | -2.22 years |
| Brain | ABCA2 | 2.76 | +0.6054 | +1.67 years |

### Sample `DEMO_006`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 69.0 | 79.0 | -10.0 | 7/7 |
| Brain | 54.1 (unreliable: most of the clock is unmeasured) | 79.0 | -24.9 | 10/118 |
| Liver | no prediction | 79.0 | — | 0/79 |
| Immune | no prediction | 79.0 | — | 0/123 |
| Organismal | no prediction | 79.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 4.23 | +2.2797 | +9.65 years |
| Heart | NPPB | 2.71 | +1.1808 | +3.20 years |
| Heart | NMRK2 | 2.41 | -0.6650 | -1.60 years |
| Heart | TNNI3 | 3.44 | +0.3192 | +1.10 years |
| Heart | MYL4 | -0.93 | +0.4579 | -0.43 years |
| Brain | BCAN | 2.02 | -5.1565 | -10.43 years |
| Brain | ADAM22 | 6.23 | +1.2619 | +7.86 years |
| Brain | ADCYAP1R1 | 4.77 | -0.4149 | -1.98 years |
| Brain | ABCA2 | 2.97 | +0.6054 | +1.80 years |
| Brain | ANGPTL7 | 5.25 | +0.3158 | +1.66 years |

### Sample `DEMO_007`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 66.2 | 69.0 | -2.8 | 7/7 |
| Brain | 43.0 (unreliable: most of the clock is unmeasured) | 69.0 | -26.0 | 10/118 |
| Liver | no prediction | 69.0 | — | 0/79 |
| Immune | no prediction | 69.0 | — | 0/123 |
| Organismal | no prediction | 69.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | NPPB | 3.45 | +1.1808 | +4.08 years |
| Heart | BMP10 | 1.17 | +2.2797 | +2.67 years |
| Heart | MYL4 | 4.23 | +0.4579 | +1.94 years |
| Heart | TNNI3 | 1.93 | +0.3192 | +0.62 years |
| Heart | NMRK2 | 0.81 | -0.6650 | -0.54 years |
| Brain | BCAN | 3.07 | -5.1565 | -15.84 years |
| Brain | ADAM22 | 1.85 | +1.2619 | +2.33 years |
| Brain | ANGPTL7 | 3.11 | +0.3158 | +0.98 years |
| Brain | ADCYAP1R1 | 2.30 | -0.4149 | -0.95 years |
| Brain | ABCA2 | 1.50 | +0.6054 | +0.91 years |

### Sample `DEMO_008`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 69.4 | 54.0 | +15.4 | 7/7 |
| Brain | 54.6 (unreliable: most of the clock is unmeasured) | 54.0 | +0.6 | 10/118 |
| Liver | no prediction | 54.0 | — | 0/79 |
| Immune | no prediction | 54.0 | — | 0/123 |
| Organismal | no prediction | 54.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 3.31 | +2.2797 | +7.55 years |
| Heart | NPPB | 2.95 | +1.1808 | +3.48 years |
| Heart | NMRK2 | 3.44 | -0.6650 | -2.29 years |
| Heart | TNNI3 | 5.80 | +0.3192 | +1.85 years |
| Heart | MYL4 | 3.13 | +0.4579 | +1.43 years |
| Brain | BCAN | 1.71 | -5.1565 | -8.81 years |
| Brain | ADAM22 | 4.31 | +1.2619 | +5.44 years |
| Brain | AMBN | 5.33 | -0.4520 | -2.41 years |
| Brain | ABCA2 | 2.97 | +0.6054 | +1.80 years |
| Brain | ANGPTL7 | 5.44 | +0.3158 | +1.72 years |

### Sample `DEMO_009`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 59.1 | 67.0 | -7.9 | 7/7 |
| Brain | 46.9 (unreliable: most of the clock is unmeasured) | 67.0 | -20.1 | 10/118 |
| Liver | no prediction | 67.0 | — | 0/79 |
| Immune | no prediction | 67.0 | — | 0/123 |
| Organismal | no prediction | 67.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | NMRK2 | 3.39 | -0.6650 | -2.26 years |
| Heart | NPPB | 1.25 | +1.1808 | +1.47 years |
| Heart | TNNI3 | 3.71 | +0.3192 | +1.18 years |
| Heart | MYL4 | 2.55 | +0.4579 | +1.17 years |
| Heart | ITGB1BP2 | 2.54 | -0.0909 | -0.23 years |
| Brain | BCAN | 2.42 | -5.1565 | -12.49 years |
| Brain | ADAM22 | 3.27 | +1.2619 | +4.13 years |
| Brain | ADCYAP1R1 | 5.03 | -0.4149 | -2.09 years |
| Brain | ABCA2 | 2.57 | +0.6054 | +1.55 years |
| Brain | AMBN | 3.17 | -0.4520 | -1.43 years |

### Sample `DEMO_010`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 65.1 | 54.0 | +11.1 | 7/7 |
| Brain | 41.6 (unreliable: most of the clock is unmeasured) | 54.0 | -12.4 | 10/118 |
| Liver | no prediction | 54.0 | — | 0/79 |
| Immune | no prediction | 54.0 | — | 0/123 |
| Organismal | no prediction | 54.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | NPPB | 4.71 | +1.1808 | +5.57 years |
| Heart | BMP10 | 1.01 | +2.2797 | +2.30 years |
| Heart | NMRK2 | 3.01 | -0.6650 | -2.00 years |
| Heart | MYL4 | 3.14 | +0.4579 | +1.44 years |
| Heart | TNNI3 | 1.21 | +0.3192 | +0.39 years |
| Brain | BCAN | 4.51 | -5.1565 | -23.25 years |
| Brain | ADAM22 | 6.29 | +1.2619 | +7.93 years |
| Brain | AMBN | 4.77 | -0.4520 | -2.16 years |
| Brain | ABCA2 | 3.48 | +0.6054 | +2.11 years |
| Brain | APOD | 7.62 | +0.2200 | +1.68 years |

### Sample `DEMO_011`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 69.0 | 54.0 | +15.0 | 7/7 |
| Brain | 47.4 (unreliable: most of the clock is unmeasured) | 54.0 | -6.6 | 10/118 |
| Liver | no prediction | 54.0 | — | 0/79 |
| Immune | no prediction | 54.0 | — | 0/123 |
| Organismal | no prediction | 54.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 3.29 | +2.2797 | +7.51 years |
| Heart | NPPB | 4.13 | +1.1808 | +4.87 years |
| Heart | NMRK2 | 2.65 | -0.6650 | -1.76 years |
| Heart | TNNI3 | 3.98 | +0.3192 | +1.27 years |
| Heart | ITGB1BP2 | 4.46 | -0.0909 | -0.41 years |
| Brain | BCAN | 2.13 | -5.1565 | -11.01 years |
| Brain | ADAM22 | 1.79 | +1.2619 | +2.26 years |
| Brain | ADCYAP1R1 | 4.86 | -0.4149 | -2.02 years |
| Brain | AMBN | 3.10 | -0.4520 | -1.40 years |
| Brain | ABCA2 | 1.76 | +0.6054 | +1.06 years |

### Sample `DEMO_012`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 72.9 | 63.0 | +9.9 | 7/7 |
| Brain | 36.6 (unreliable: most of the clock is unmeasured) | 63.0 | -26.4 | 10/118 |
| Liver | no prediction | 63.0 | — | 0/79 |
| Immune | no prediction | 63.0 | — | 0/123 |
| Organismal | no prediction | 63.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 4.11 | +2.2797 | +9.37 years |
| Heart | NPPB | 4.19 | +1.1808 | +4.94 years |
| Heart | MYL4 | 2.67 | +0.4579 | +1.22 years |
| Heart | NMRK2 | 0.88 | -0.6650 | -0.58 years |
| Heart | TNNI3 | 1.54 | +0.3192 | +0.49 years |
| Brain | BCAN | 4.25 | -5.1565 | -21.94 years |
| Brain | AMBN | 6.09 | -0.4520 | -2.75 years |
| Brain | ABCA2 | 3.78 | +0.6054 | +2.29 years |
| Brain | ADAM22 | 1.74 | +1.2619 | +2.20 years |
| Brain | ANGPTL7 | 3.58 | +0.3158 | +1.13 years |

### Sample `DEMO_013`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 68.3 | 37.0 | +31.3 | 7/7 |
| Brain | 52.2 (unreliable: most of the clock is unmeasured) | 37.0 | +15.2 | 10/118 |
| Liver | no prediction | 37.0 | — | 0/79 |
| Immune | no prediction | 37.0 | — | 0/123 |
| Organismal | no prediction | 37.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 3.26 | +2.2797 | +7.43 years |
| Heart | NPPB | 1.64 | +1.1808 | +1.93 years |
| Heart | MYL4 | 3.54 | +0.4579 | +1.62 years |
| Heart | NMRK2 | 2.37 | -0.6650 | -1.58 years |
| Heart | TNNI3 | 4.18 | +0.3192 | +1.33 years |
| Brain | BCAN | 1.30 | -5.1565 | -6.73 years |
| Brain | ABCA2 | 5.30 | +0.6054 | +3.21 years |
| Brain | ADAM22 | 2.10 | +1.2619 | +2.65 years |
| Brain | AMBN | 5.63 | -0.4520 | -2.55 years |
| Brain | ATP1B2 | 5.86 | -0.2163 | -1.27 years |

### Sample `DEMO_014`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 72.0 | 39.0 | +33.0 | 7/7 |
| Brain | 36.1 (unreliable: most of the clock is unmeasured) | 39.0 | -2.9 | 10/118 |
| Liver | no prediction | 39.0 | — | 0/79 |
| Immune | no prediction | 39.0 | — | 0/123 |
| Organismal | no prediction | 39.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.83 | +2.2797 | +6.44 years |
| Heart | NPPB | 5.10 | +1.1808 | +6.03 years |
| Heart | MYL4 | 5.22 | +0.4579 | +2.39 years |
| Heart | NMRK2 | 2.49 | -0.6650 | -1.65 years |
| Heart | TNNI3 | 4.74 | +0.3192 | +1.51 years |
| Brain | BCAN | 3.79 | -5.1565 | -19.57 years |
| Brain | ABCA2 | 2.84 | +0.6054 | +1.72 years |
| Brain | ADCYAP1R1 | 3.01 | -0.4149 | -1.25 years |
| Brain | AMBN | 2.63 | -0.4520 | -1.19 years |
| Brain | APLP1 | 1.95 | -0.1260 | -0.25 years |

### Sample `DEMO_015`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 64.8 | 53.0 | +11.8 | 7/7 |
| Brain | 32.4 (unreliable: most of the clock is unmeasured) | 53.0 | -20.6 | 10/118 |
| Liver | no prediction | 53.0 | — | 0/79 |
| Immune | no prediction | 53.0 | — | 0/123 |
| Organismal | no prediction | 53.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.55 | +2.2797 | +5.81 years |
| Heart | NMRK2 | 1.80 | -0.6650 | -1.20 years |
| Heart | NPPB | 0.90 | +1.1808 | +1.06 years |
| Heart | MYL4 | 2.22 | +0.4579 | +1.02 years |
| Heart | TNNI3 | 1.77 | +0.3192 | +0.56 years |
| Brain | BCAN | 5.16 | -5.1565 | -26.62 years |
| Brain | ADAM22 | 2.21 | +1.2619 | +2.79 years |
| Brain | ABCA2 | 3.60 | +0.6054 | +2.18 years |
| Brain | AMBN | 4.46 | -0.4520 | -2.01 years |
| Brain | ADCYAP1R1 | 3.07 | -0.4149 | -1.27 years |

### Sample `DEMO_016`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 64.0 | 48.0 | +16.1 | 7/7 |
| Brain | 62.6 (unreliable: most of the clock is unmeasured) | 48.0 | +14.6 | 10/118 |
| Liver | no prediction | 48.0 | — | 0/79 |
| Immune | no prediction | 48.0 | — | 0/123 |
| Organismal | no prediction | 48.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | NPPB | 3.88 | +1.1808 | +4.58 years |
| Heart | NMRK2 | 2.76 | -0.6650 | -1.83 years |
| Heart | BMP10 | 0.78 | +2.2797 | +1.78 years |
| Heart | TNNI3 | 4.45 | +0.3192 | +1.42 years |
| Heart | MYL4 | 1.79 | +0.4579 | +0.82 years |
| Brain | BCAN | -0.71 | -5.1565 | +3.65 years |
| Brain | ABCA2 | 4.04 | +0.6054 | +2.44 years |
| Brain | ADAM22 | 1.86 | +1.2619 | +2.35 years |
| Brain | AMBN | 3.97 | -0.4520 | -1.79 years |
| Brain | ADCYAP1R1 | 2.33 | -0.4149 | -0.96 years |

### Sample `DEMO_017`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 68.9 | 64.0 | +4.9 | 7/7 |
| Brain | 49.9 (unreliable: most of the clock is unmeasured) | 64.0 | -14.1 | 10/118 |
| Liver | no prediction | 64.0 | — | 0/79 |
| Immune | no prediction | 64.0 | — | 0/123 |
| Organismal | no prediction | 64.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | NPPB | 6.29 | +1.1808 | +7.42 years |
| Heart | BMP10 | 1.92 | +2.2797 | +4.38 years |
| Heart | NMRK2 | 3.61 | -0.6650 | -2.40 years |
| Heart | TNNI3 | 3.62 | +0.3192 | +1.16 years |
| Heart | MYL4 | 2.25 | +0.4579 | +1.03 years |
| Brain | BCAN | 1.80 | -5.1565 | -9.31 years |
| Brain | ADAM22 | 3.23 | +1.2619 | +4.07 years |
| Brain | AMBN | 5.05 | -0.4520 | -2.28 years |
| Brain | ADCYAP1R1 | 3.93 | -0.4149 | -1.63 years |
| Brain | ABCA2 | 2.40 | +0.6054 | +1.45 years |

### Sample `DEMO_018`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 63.7 | 49.0 | +14.7 | 7/7 |
| Brain | 42.9 (unreliable: most of the clock is unmeasured) | 49.0 | -6.2 | 10/118 |
| Liver | no prediction | 49.0 | — | 0/79 |
| Immune | no prediction | 49.0 | — | 0/123 |
| Organismal | no prediction | 49.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 2.31 | +2.2797 | +5.26 years |
| Heart | NMRK2 | 5.83 | -0.6650 | -3.88 years |
| Heart | MYL4 | 4.37 | +0.4579 | +2.00 years |
| Heart | NPPB | 1.51 | +1.1808 | +1.79 years |
| Heart | TNNI3 | 4.23 | +0.3192 | +1.35 years |
| Brain | BCAN | 3.87 | -5.1565 | -19.94 years |
| Brain | ADAM22 | 3.51 | +1.2619 | +4.43 years |
| Brain | ABCA2 | 3.34 | +0.6054 | +2.02 years |
| Brain | ANGPTL7 | 3.55 | +0.3158 | +1.12 years |
| Brain | AMBN | 1.55 | -0.4520 | -0.70 years |

### Sample `DEMO_019`

| Organ | Predicted age | Chronological | Raw delta | Proteins used |
|-------|---------------|---------------|-----------|---------------|
| Heart | 71.3 | 43.0 | +28.3 | 7/7 |
| Brain | 49.1 (unreliable: most of the clock is unmeasured) | 43.0 | +6.1 | 10/118 |
| Liver | no prediction | 43.0 | — | 0/79 |
| Immune | no prediction | 43.0 | — | 0/123 |
| Organismal | no prediction | 43.0 | — | 0/1561 |

No age exists for Liver, Immune, Organismal in this sample: none of the proteins that carry weight in those models was measured. Do not use the model intercept, the coefficient file or another organ's age as a stand-in, and do not say whether those organs are older or younger than the person: there is no number to compare.

Largest contributions (up to 5 per organ; all are in `tables/protein_contributions.csv`):

| Organ | Protein | NPX | Coefficient | Contribution |
|-------|---------|-----|-------------|--------------|
| Heart | BMP10 | 4.59 | +2.2797 | +10.45 years |
| Heart | NPPB | 2.15 | +1.1808 | +2.54 years |
| Heart | NMRK2 | 3.26 | -0.6650 | -2.17 years |
| Heart | TNNI3 | 5.84 | +0.3192 | +1.87 years |
| Heart | MYL4 | 3.49 | +0.4579 | +1.60 years |
| Brain | BCAN | 2.69 | -5.1565 | -13.90 years |
| Brain | ADAM22 | 5.81 | +1.2619 | +7.34 years |
| Brain | ABCA2 | 3.02 | +0.6054 | +1.83 years |
| Brain | AMBN | 4.03 | -0.4520 | -1.82 years |
| Brain | ADCYAP1R1 | 2.79 | -0.4149 | -1.16 years |

## Input Sanity

- The values are not centred near 0 (median 3.01). Olink Explore NPX, which the clocks were trained on, is. The offset shifts every predicted age, so do not read these as ages; at most compare samples within this file.

## How prediction works

```
predicted_age = intercept + Σ (protein_NPX × coefficient)
```

"Proteins used" counts proteins with a value and a nonzero weight, out of all with a nonzero weight. An organ with none has no prediction. The fewer are used, the more the result is just the training mean of about 57 years.

Coefficients are downloaded from the pinned [organAging](https://github.com/ludgergoeminne/organAging) repository.
Delta values are the raw predicted-minus-chronological gap, not age-residualised acceleration.

ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.\
""", 'tables/protein_contributions.csv': """\
sample_id,organ,protein,npx,coefficient,contribution,unit
DEMO_000,Heart,BMP10,2.099,2.279733,4.7852,years
DEMO_000,Heart,NPPB,3.386,1.180802,3.9982,years
DEMO_000,Heart,NMRK2,2.205,-0.665022,-1.4664,years
DEMO_000,Heart,MYL4,3.542,0.457943,1.622,years
DEMO_000,Heart,TNNI3,3.783,0.319165,1.2074,years
DEMO_000,Heart,ITGB1BP2,3.515,-0.090852,-0.3193,years
DEMO_000,Heart,PXDNL,3.149,0.090366,0.2846,years
DEMO_000,Brain,BCAN,3.39,-5.156511,-17.4806,years
DEMO_000,Brain,ADAM22,3.147,1.261917,3.9713,years
DEMO_000,Brain,ABCA2,1.922,0.605362,1.1635,years
DEMO_000,Brain,AMBN,3.18,-0.452049,-1.4375,years
DEMO_000,Brain,ADCYAP1R1,4.426,-0.414915,-1.8364,years
DEMO_000,Brain,ANGPTL7,4.588,0.315781,1.4488,years
DEMO_000,Brain,APOD,2.204,0.220026,0.4849,years
DEMO_000,Brain,ATP1B2,5.531,-0.216323,-1.1965,years
DEMO_000,Brain,APLP1,2.229,-0.126028,-0.2809,years
DEMO_000,Brain,ATP6V1G2,3.073,-0.030568,-0.0939,years
DEMO_001,Heart,BMP10,2.562,2.279733,5.8407,years
DEMO_001,Heart,NPPB,2.888,1.180802,3.4102,years
DEMO_001,Heart,NMRK2,3.77,-0.665022,-2.5071,years
DEMO_001,Heart,MYL4,2.032,0.457943,0.9305,years
DEMO_001,Heart,TNNI3,3.445,0.319165,1.0995,years
DEMO_001,Heart,ITGB1BP2,0.355,-0.090852,-0.0323,years
DEMO_001,Heart,PXDNL,2.245,0.090366,0.2029,years
DEMO_001,Brain,BCAN,1.644,-5.156511,-8.4773,years
DEMO_001,Brain,ADAM22,1.84,1.261917,2.3219,years
DEMO_001,Brain,ABCA2,2.68,0.605362,1.6224,years
DEMO_001,Brain,AMBN,3.772,-0.452049,-1.7051,years
DEMO_001,Brain,ADCYAP1R1,2.135,-0.414915,-0.8858,years
DEMO_001,Brain,ANGPTL7,0.362,0.315781,0.1143,years
DEMO_001,Brain,APOD,2.136,0.220026,0.47,years
DEMO_001,Brain,ATP1B2,4.322,-0.216323,-0.9349,years
DEMO_001,Brain,APLP1,1.411,-0.126028,-0.1778,years
DEMO_001,Brain,ATP6V1G2,1.754,-0.030568,-0.0536,years
DEMO_002,Heart,BMP10,2.097,2.279733,4.7806,years
DEMO_002,Heart,NPPB,0.122,1.180802,0.1441,years
DEMO_002,Heart,NMRK2,3.146,-0.665022,-2.0922,years
DEMO_002,Heart,MYL4,3.542,0.457943,1.622,years
DEMO_002,Heart,TNNI3,3.376,0.319165,1.0775,years
DEMO_002,Heart,ITGB1BP2,3.486,-0.090852,-0.3167,years
DEMO_002,Heart,PXDNL,0.674,0.090366,0.0609,years
DEMO_002,Brain,BCAN,3.958,-5.156511,-20.4095,years
DEMO_002,Brain,ADAM22,3.037,1.261917,3.8324,years
DEMO_002,Brain,ABCA2,3.466,0.605362,2.0982,years
DEMO_002,Brain,AMBN,4.067,-0.452049,-1.8385,years
DEMO_002,Brain,ADCYAP1R1,1.652,-0.414915,-0.6854,years
DEMO_002,Brain,ANGPTL7,1.225,0.315781,0.3868,years
DEMO_002,Brain,APOD,2.587,0.220026,0.5692,years
DEMO_002,Brain,ATP1B2,2.988,-0.216323,-0.6464,years
DEMO_002,Brain,APLP1,2.906,-0.126028,-0.3662,years
DEMO_002,Brain,ATP6V1G2,3.406,-0.030568,-0.1041,years
DEMO_003,Heart,BMP10,5.778,2.279733,13.1723,years
DEMO_003,Heart,NPPB,2.96,1.180802,3.4952,years
DEMO_003,Heart,NMRK2,4.453,-0.665022,-2.9613,years
DEMO_003,Heart,MYL4,5.307,0.457943,2.4303,years
DEMO_003,Heart,TNNI3,3.52,0.319165,1.1235,years
DEMO_003,Heart,ITGB1BP2,2.422,-0.090852,-0.22,years
DEMO_003,Heart,PXDNL,3.103,0.090366,0.2804,years
DEMO_003,Brain,BCAN,0.508,-5.156511,-2.6195,years
DEMO_003,Brain,ADAM22,3.747,1.261917,4.7284,years
DEMO_003,Brain,ABCA2,5.213,0.605362,3.1558,years
DEMO_003,Brain,AMBN,1.313,-0.452049,-0.5935,years
DEMO_003,Brain,ADCYAP1R1,3.738,-0.414915,-1.551,years
DEMO_003,Brain,ANGPTL7,-0.059,0.315781,-0.0186,years
DEMO_003,Brain,APOD,-0.453,0.220026,-0.0997,years
DEMO_003,Brain,ATP1B2,5.22,-0.216323,-1.1292,years
DEMO_003,Brain,APLP1,4.433,-0.126028,-0.5587,years
DEMO_003,Brain,ATP6V1G2,2.925,-0.030568,-0.0894,years
DEMO_004,Heart,BMP10,2.98,2.279733,6.7936,years
DEMO_004,Heart,NPPB,3.09,1.180802,3.6487,years
DEMO_004,Heart,NMRK2,1.947,-0.665022,-1.2948,years
DEMO_004,Heart,MYL4,2.946,0.457943,1.3491,years
DEMO_004,Heart,TNNI3,1.98,0.319165,0.6319,years
DEMO_004,Heart,ITGB1BP2,1.985,-0.090852,-0.1803,years
DEMO_004,Heart,PXDNL,1.407,0.090366,0.1271,years
DEMO_004,Brain,BCAN,2.901,-5.156511,-14.959,years
DEMO_004,Brain,ADAM22,5.177,1.261917,6.5329,years
DEMO_004,Brain,ABCA2,4.286,0.605362,2.5946,years
DEMO_004,Brain,AMBN,0.699,-0.452049,-0.316,years
DEMO_004,Brain,ADCYAP1R1,1.02,-0.414915,-0.4232,years
DEMO_004,Brain,ANGPTL7,2.596,0.315781,0.8198,years
DEMO_004,Brain,APOD,0.727,0.220026,0.16,years
DEMO_004,Brain,ATP1B2,3.116,-0.216323,-0.6741,years
DEMO_004,Brain,APLP1,1.521,-0.126028,-0.1917,years
DEMO_004,Brain,ATP6V1G2,2.642,-0.030568,-0.0808,years
DEMO_005,Heart,BMP10,1.413,2.279733,3.2213,years
DEMO_005,Heart,NPPB,6.695,1.180802,7.9055,years
DEMO_005,Heart,NMRK2,2.509,-0.665022,-1.6685,years
DEMO_005,Heart,MYL4,5.347,0.457943,2.4486,years
DEMO_005,Heart,TNNI3,3.348,0.319165,1.0686,years
DEMO_005,Heart,ITGB1BP2,3.918,-0.090852,-0.356,years
DEMO_005,Heart,PXDNL,3.71,0.090366,0.3353,years
DEMO_005,Brain,BCAN,1.183,-5.156511,-6.1002,years
DEMO_005,Brain,ADAM22,4.439,1.261917,5.6016,years
DEMO_005,Brain,ABCA2,2.76,0.605362,1.6708,years
DEMO_005,Brain,AMBN,4.917,-0.452049,-2.2227,years
DEMO_005,Brain,ADCYAP1R1,5.747,-0.414915,-2.3845,years
DEMO_005,Brain,ANGPTL7,4.076,0.315781,1.2871,years
DEMO_005,Brain,APOD,5.05,0.220026,1.1111,years
DEMO_005,Brain,ATP1B2,1.708,-0.216323,-0.3695,years
DEMO_005,Brain,APLP1,3.756,-0.126028,-0.4734,years
DEMO_005,Brain,ATP6V1G2,1.639,-0.030568,-0.0501,years
DEMO_006,Heart,BMP10,4.234,2.279733,9.6524,years
DEMO_006,Heart,NPPB,2.711,1.180802,3.2012,years
DEMO_006,Heart,NMRK2,2.412,-0.665022,-1.604,years
DEMO_006,Heart,MYL4,-0.93,0.457943,-0.4259,years
DEMO_006,Heart,TNNI3,3.44,0.319165,1.0979,years
DEMO_006,Heart,ITGB1BP2,4.546,-0.090852,-0.413,years
DEMO_006,Heart,PXDNL,1.621,0.090366,0.1465,years
DEMO_006,Brain,BCAN,2.022,-5.156511,-10.4265,years
DEMO_006,Brain,ADAM22,6.23,1.261917,7.8617,years
DEMO_006,Brain,ABCA2,2.971,0.605362,1.7985,years
DEMO_006,Brain,AMBN,3.498,-0.452049,-1.5813,years
DEMO_006,Brain,ADCYAP1R1,4.769,-0.414915,-1.9787,years
DEMO_006,Brain,ANGPTL7,5.254,0.315781,1.6591,years
DEMO_006,Brain,APOD,5.467,0.220026,1.2029,years
DEMO_006,Brain,ATP1B2,5.285,-0.216323,-1.1433,years
DEMO_006,Brain,APLP1,2.205,-0.126028,-0.2779,years
DEMO_006,Brain,ATP6V1G2,2.135,-0.030568,-0.0653,years
DEMO_007,Heart,BMP10,1.169,2.279733,2.665,years
DEMO_007,Heart,NPPB,3.452,1.180802,4.0761,years
DEMO_007,Heart,NMRK2,0.805,-0.665022,-0.5353,years
DEMO_007,Heart,MYL4,4.233,0.457943,1.9385,years
DEMO_007,Heart,TNNI3,1.928,0.319165,0.6154,years
DEMO_007,Heart,ITGB1BP2,4.397,-0.090852,-0.3995,years
DEMO_007,Heart,PXDNL,5.325,0.090366,0.4812,years
DEMO_007,Brain,BCAN,3.071,-5.156511,-15.8356,years
DEMO_007,Brain,ADAM22,1.849,1.261917,2.3333,years
DEMO_007,Brain,ABCA2,1.496,0.605362,0.9056,years
DEMO_007,Brain,AMBN,1.877,-0.452049,-0.8485,years
DEMO_007,Brain,ADCYAP1R1,2.296,-0.414915,-0.9526,years
DEMO_007,Brain,ANGPTL7,3.111,0.315781,0.9824,years
DEMO_007,Brain,APOD,2.626,0.220026,0.5778,years
DEMO_007,Brain,ATP1B2,3.808,-0.216323,-0.8238,years
DEMO_007,Brain,APLP1,1.811,-0.126028,-0.2282,years
DEMO_007,Brain,ATP6V1G2,4.133,-0.030568,-0.1263,years
DEMO_008,Heart,BMP10,3.313,2.279733,7.5528,years
DEMO_008,Heart,NPPB,2.948,1.180802,3.481,years
DEMO_008,Heart,NMRK2,3.444,-0.665022,-2.2903,years
DEMO_008,Heart,MYL4,3.131,0.457943,1.4338,years
DEMO_008,Heart,TNNI3,5.799,0.319165,1.8508,years
DEMO_008,Heart,ITGB1BP2,1.741,-0.090852,-0.1582,years
DEMO_008,Heart,PXDNL,1.825,0.090366,0.1649,years
DEMO_008,Brain,BCAN,1.709,-5.156511,-8.8125,years
DEMO_008,Brain,ADAM22,4.308,1.261917,5.4363,years
DEMO_008,Brain,ABCA2,2.972,0.605362,1.7991,years
DEMO_008,Brain,AMBN,5.327,-0.452049,-2.4081,years
DEMO_008,Brain,ADCYAP1R1,0.43,-0.414915,-0.1784,years
DEMO_008,Brain,ANGPTL7,5.443,0.315781,1.7188,years
DEMO_008,Brain,APOD,3.865,0.220026,0.8504,years
DEMO_008,Brain,ATP1B2,1.444,-0.216323,-0.3124,years
DEMO_008,Brain,APLP1,2.839,-0.126028,-0.3578,years
DEMO_008,Brain,ATP6V1G2,3.751,-0.030568,-0.1147,years
DEMO_009,Heart,BMP10,0.06,2.279733,0.1368,years
DEMO_009,Heart,NPPB,1.247,1.180802,1.4725,years
DEMO_009,Heart,NMRK2,3.392,-0.665022,-2.2558,years
DEMO_009,Heart,MYL4,2.551,0.457943,1.1682,years
DEMO_009,Heart,TNNI3,3.711,0.319165,1.1844,years
DEMO_009,Heart,ITGB1BP2,2.536,-0.090852,-0.2304,years
DEMO_009,Heart,PXDNL,2.517,0.090366,0.2275,years
DEMO_009,Brain,BCAN,2.423,-5.156511,-12.4942,years
DEMO_009,Brain,ADAM22,3.275,1.261917,4.1328,years
DEMO_009,Brain,ABCA2,2.567,0.605362,1.554,years
DEMO_009,Brain,AMBN,3.174,-0.452049,-1.4348,years
DEMO_009,Brain,ADCYAP1R1,5.031,-0.414915,-2.0874,years
DEMO_009,Brain,ANGPTL7,0.93,0.315781,0.2937,years
DEMO_009,Brain,APOD,3.467,0.220026,0.7628,years
DEMO_009,Brain,ATP1B2,2.714,-0.216323,-0.5871,years
DEMO_009,Brain,APLP1,1.447,-0.126028,-0.1824,years
DEMO_009,Brain,ATP6V1G2,1.534,-0.030568,-0.0469,years
DEMO_010,Heart,BMP10,1.008,2.279733,2.298,years
DEMO_010,Heart,NPPB,4.714,1.180802,5.5663,years
DEMO_010,Heart,NMRK2,3.008,-0.665022,-2.0004,years
DEMO_010,Heart,MYL4,3.138,0.457943,1.437,years
DEMO_010,Heart,TNNI3,1.213,0.319165,0.3871,years
DEMO_010,Heart,ITGB1BP2,3.497,-0.090852,-0.3177,years
DEMO_010,Heart,PXDNL,4.22,0.090366,0.3813,years
DEMO_010,Brain,BCAN,4.509,-5.156511,-23.2507,years
DEMO_010,Brain,ADAM22,6.285,1.261917,7.9311,years
DEMO_010,Brain,ABCA2,3.484,0.605362,2.1091,years
DEMO_010,Brain,AMBN,4.769,-0.452049,-2.1558,years
DEMO_010,Brain,ADCYAP1R1,2.828,-0.414915,-1.1734,years
DEMO_010,Brain,ANGPTL7,0.445,0.315781,0.1405,years
DEMO_010,Brain,APOD,7.618,0.220026,1.6762,years
DEMO_010,Brain,ATP1B2,1.687,-0.216323,-0.3649,years
DEMO_010,Brain,APLP1,2.17,-0.126028,-0.2735,years
DEMO_010,Brain,ATP6V1G2,3.149,-0.030568,-0.0963,years
DEMO_011,Heart,BMP10,3.295,2.279733,7.5117,years
DEMO_011,Heart,NPPB,4.128,1.180802,4.8744,years
DEMO_011,Heart,NMRK2,2.648,-0.665022,-1.761,years
DEMO_011,Heart,MYL4,0.019,0.457943,0.0087,years
DEMO_011,Heart,TNNI3,3.985,0.319165,1.2719,years
DEMO_011,Heart,ITGB1BP2,4.463,-0.090852,-0.4055,years
DEMO_011,Heart,PXDNL,1.154,0.090366,0.1043,years
DEMO_011,Brain,BCAN,2.135,-5.156511,-11.0092,years
DEMO_011,Brain,ADAM22,1.788,1.261917,2.2563,years
DEMO_011,Brain,ABCA2,1.759,0.605362,1.0648,years
DEMO_011,Brain,AMBN,3.101,-0.452049,-1.4018,years
DEMO_011,Brain,ADCYAP1R1,4.857,-0.414915,-2.0152,years
DEMO_011,Brain,ANGPTL7,2.917,0.315781,0.9211,years
DEMO_011,Brain,APOD,4.679,0.220026,1.0295,years
DEMO_011,Brain,ATP1B2,0.926,-0.216323,-0.2003,years
DEMO_011,Brain,APLP1,1.203,-0.126028,-0.1516,years
DEMO_011,Brain,ATP6V1G2,4.127,-0.030568,-0.1262,years
DEMO_012,Heart,BMP10,4.108,2.279733,9.3651,years
DEMO_012,Heart,NPPB,4.187,1.180802,4.944,years
DEMO_012,Heart,NMRK2,0.877,-0.665022,-0.5832,years
DEMO_012,Heart,MYL4,2.67,0.457943,1.2227,years
DEMO_012,Heart,TNNI3,1.538,0.319165,0.4909,years
DEMO_012,Heart,ITGB1BP2,2.281,-0.090852,-0.2072,years
DEMO_012,Heart,PXDNL,3.341,0.090366,0.3019,years
DEMO_012,Brain,BCAN,4.254,-5.156511,-21.9358,years
DEMO_012,Brain,ADAM22,1.74,1.261917,2.1957,years
DEMO_012,Brain,ABCA2,3.779,0.605362,2.2877,years
DEMO_012,Brain,AMBN,6.091,-0.452049,-2.7534,years
DEMO_012,Brain,ADCYAP1R1,0.608,-0.414915,-0.2523,years
DEMO_012,Brain,ANGPTL7,3.576,0.315781,1.1292,years
DEMO_012,Brain,APOD,2.808,0.220026,0.6178,years
DEMO_012,Brain,ATP1B2,4.389,-0.216323,-0.9494,years
DEMO_012,Brain,APLP1,5.947,-0.126028,-0.7495,years
DEMO_012,Brain,ATP6V1G2,0.496,-0.030568,-0.0152,years
DEMO_013,Heart,BMP10,3.257,2.279733,7.4251,years
DEMO_013,Heart,NPPB,1.636,1.180802,1.9318,years
DEMO_013,Heart,NMRK2,2.369,-0.665022,-1.5754,years
DEMO_013,Heart,MYL4,3.536,0.457943,1.6193,years
DEMO_013,Heart,TNNI3,4.181,0.319165,1.3344,years
DEMO_013,Heart,ITGB1BP2,2.722,-0.090852,-0.2473,years
DEMO_013,Heart,PXDNL,4.961,0.090366,0.4483,years
DEMO_013,Brain,BCAN,1.305,-5.156511,-6.7292,years
DEMO_013,Brain,ADAM22,2.101,1.261917,2.6513,years
DEMO_013,Brain,ABCA2,5.299,0.605362,3.2078,years
DEMO_013,Brain,AMBN,5.633,-0.452049,-2.5464,years
DEMO_013,Brain,ADCYAP1R1,2.101,-0.414915,-0.8717,years
DEMO_013,Brain,ANGPTL7,2.951,0.315781,0.9319,years
DEMO_013,Brain,APOD,1.567,0.220026,0.3448,years
DEMO_013,Brain,ATP1B2,5.864,-0.216323,-1.2685,years
DEMO_013,Brain,APLP1,3.053,-0.126028,-0.3848,years
DEMO_013,Brain,ATP6V1G2,3.815,-0.030568,-0.1166,years
DEMO_014,Heart,BMP10,2.827,2.279733,6.4448,years
DEMO_014,Heart,NPPB,5.104,1.180802,6.0268,years
DEMO_014,Heart,NMRK2,2.486,-0.665022,-1.6532,years
DEMO_014,Heart,MYL4,5.217,0.457943,2.3891,years
DEMO_014,Heart,TNNI3,4.738,0.319165,1.5122,years
DEMO_014,Heart,ITGB1BP2,1.34,-0.090852,-0.1217,years
DEMO_014,Heart,PXDNL,0.589,0.090366,0.0532,years
DEMO_014,Brain,BCAN,3.795,-5.156511,-19.569,years
DEMO_014,Brain,ADAM22,-0.186,1.261917,-0.2347,years
DEMO_014,Brain,ABCA2,2.837,0.605362,1.7174,years
DEMO_014,Brain,AMBN,2.627,-0.452049,-1.1875,years
DEMO_014,Brain,ADCYAP1R1,3.008,-0.414915,-1.2481,years
DEMO_014,Brain,ANGPTL7,-0.101,0.315781,-0.0319,years
DEMO_014,Brain,APOD,0.59,0.220026,0.1298,years
DEMO_014,Brain,ATP1B2,0.902,-0.216323,-0.1951,years
DEMO_014,Brain,APLP1,1.95,-0.126028,-0.2458,years
DEMO_014,Brain,ATP6V1G2,2.006,-0.030568,-0.0613,years
DEMO_015,Heart,BMP10,2.548,2.279733,5.8088,years
DEMO_015,Heart,NPPB,0.897,1.180802,1.0592,years
DEMO_015,Heart,NMRK2,1.797,-0.665022,-1.195,years
DEMO_015,Heart,MYL4,2.223,0.457943,1.018,years
DEMO_015,Heart,TNNI3,1.769,0.319165,0.5646,years
DEMO_015,Heart,ITGB1BP2,1.206,-0.090852,-0.1096,years
DEMO_015,Heart,PXDNL,3.277,0.090366,0.2961,years
DEMO_015,Brain,BCAN,5.162,-5.156511,-26.6179,years
DEMO_015,Brain,ADAM22,2.211,1.261917,2.7901,years
DEMO_015,Brain,ABCA2,3.603,0.605362,2.1811,years
DEMO_015,Brain,AMBN,4.457,-0.452049,-2.0148,years
DEMO_015,Brain,ADCYAP1R1,3.07,-0.414915,-1.2738,years
DEMO_015,Brain,ANGPTL7,2.866,0.315781,0.905,years
DEMO_015,Brain,APOD,3.305,0.220026,0.7272,years
DEMO_015,Brain,ATP1B2,3.844,-0.216323,-0.8315,years
DEMO_015,Brain,APLP1,3.321,-0.126028,-0.4185,years
DEMO_015,Brain,ATP6V1G2,3.856,-0.030568,-0.1179,years
DEMO_016,Heart,BMP10,0.782,2.279733,1.7828,years
DEMO_016,Heart,NPPB,3.88,1.180802,4.5815,years
DEMO_016,Heart,NMRK2,2.758,-0.665022,-1.8341,years
DEMO_016,Heart,MYL4,1.787,0.457943,0.8183,years
DEMO_016,Heart,TNNI3,4.445,0.319165,1.4187,years
DEMO_016,Heart,ITGB1BP2,4.219,-0.090852,-0.3833,years
DEMO_016,Heart,PXDNL,3.39,0.090366,0.3063,years
DEMO_016,Brain,BCAN,-0.707,-5.156511,3.6457,years
DEMO_016,Brain,ADAM22,1.861,1.261917,2.3484,years
DEMO_016,Brain,ABCA2,4.035,0.605362,2.4426,years
DEMO_016,Brain,AMBN,3.968,-0.452049,-1.7937,years
DEMO_016,Brain,ADCYAP1R1,2.325,-0.414915,-0.9647,years
DEMO_016,Brain,ANGPTL7,1.043,0.315781,0.3294,years
DEMO_016,Brain,APOD,1.865,0.220026,0.4103,years
DEMO_016,Brain,ATP1B2,2.024,-0.216323,-0.4378,years
DEMO_016,Brain,APLP1,2.832,-0.126028,-0.3569,years
DEMO_016,Brain,ATP6V1G2,1.855,-0.030568,-0.0567,years
DEMO_017,Heart,BMP10,1.92,2.279733,4.3771,years
DEMO_017,Heart,NPPB,6.286,1.180802,7.4225,years
DEMO_017,Heart,NMRK2,3.606,-0.665022,-2.3981,years
DEMO_017,Heart,MYL4,2.247,0.457943,1.029,years
DEMO_017,Heart,TNNI3,3.619,0.319165,1.1551,years
DEMO_017,Heart,ITGB1BP2,5.034,-0.090852,-0.4573,years
DEMO_017,Heart,PXDNL,4.173,0.090366,0.3771,years
DEMO_017,Brain,BCAN,1.805,-5.156511,-9.3075,years
DEMO_017,Brain,ADAM22,3.226,1.261917,4.0709,years
DEMO_017,Brain,ABCA2,2.398,0.605362,1.4517,years
DEMO_017,Brain,AMBN,5.053,-0.452049,-2.2842,years
DEMO_017,Brain,ADCYAP1R1,3.934,-0.414915,-1.6323,years
DEMO_017,Brain,ANGPTL7,4.005,0.315781,1.2647,years
DEMO_017,Brain,APOD,0.867,0.220026,0.1908,years
DEMO_017,Brain,ATP1B2,2.269,-0.216323,-0.4908,years
DEMO_017,Brain,APLP1,2.669,-0.126028,-0.3364,years
DEMO_017,Brain,ATP6V1G2,0.293,-0.030568,-0.009,years
DEMO_018,Heart,BMP10,2.309,2.279733,5.2639,years
DEMO_018,Heart,NPPB,1.514,1.180802,1.7877,years
DEMO_018,Heart,NMRK2,5.829,-0.665022,-3.8764,years
DEMO_018,Heart,MYL4,4.373,0.457943,2.0026,years
DEMO_018,Heart,TNNI3,4.233,0.319165,1.351,years
DEMO_018,Heart,ITGB1BP2,2.892,-0.090852,-0.2627,years
DEMO_018,Heart,PXDNL,1.145,0.090366,0.1035,years
DEMO_018,Brain,BCAN,3.866,-5.156511,-19.9351,years
DEMO_018,Brain,ADAM22,3.513,1.261917,4.4331,years
DEMO_018,Brain,ABCA2,3.336,0.605362,2.0195,years
DEMO_018,Brain,AMBN,1.553,-0.452049,-0.702,years
DEMO_018,Brain,ADCYAP1R1,1.399,-0.414915,-0.5805,years
DEMO_018,Brain,ANGPTL7,3.55,0.315781,1.121,years
DEMO_018,Brain,APOD,2.03,0.220026,0.4467,years
DEMO_018,Brain,ATP1B2,2.111,-0.216323,-0.4567,years
DEMO_018,Brain,APLP1,3.921,-0.126028,-0.4942,years
DEMO_018,Brain,ATP6V1G2,0.559,-0.030568,-0.0171,years
DEMO_019,Heart,BMP10,4.586,2.279733,10.4549,years
DEMO_019,Heart,NPPB,2.151,1.180802,2.5399,years
DEMO_019,Heart,NMRK2,3.262,-0.665022,-2.1693,years
DEMO_019,Heart,MYL4,3.493,0.457943,1.5996,years
DEMO_019,Heart,TNNI3,5.845,0.319165,1.8655,years
DEMO_019,Heart,ITGB1BP2,4.505,-0.090852,-0.4093,years
DEMO_019,Heart,PXDNL,1.019,0.090366,0.0921,years
DEMO_019,Brain,BCAN,2.695,-5.156511,-13.8968,years
DEMO_019,Brain,ADAM22,5.814,1.261917,7.3368,years
DEMO_019,Brain,ABCA2,3.019,0.605362,1.8276,years
DEMO_019,Brain,AMBN,4.029,-0.452049,-1.8213,years
DEMO_019,Brain,ADCYAP1R1,2.786,-0.414915,-1.156,years
DEMO_019,Brain,ANGPTL7,1.59,0.315781,0.5021,years
DEMO_019,Brain,APOD,1.378,0.220026,0.3032,years
DEMO_019,Brain,ATP1B2,1.704,-0.216323,-0.3686,years
DEMO_019,Brain,APLP1,4.136,-0.126028,-0.5213,years
DEMO_019,Brain,ATP6V1G2,3.072,-0.030568,-0.0939,years
"""})
