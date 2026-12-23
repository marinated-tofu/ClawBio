"""Hand-worked answers for the Goeminne 2025 organ clocks.

Coefficients are the real Heart row of organAging commit 5147b03, fold 1
(data/output_Python/instance_0/chronological_models/Heart_coefs_GTEx_4x_FC.csv, read 2026-12-23),
so nothing here needs the network.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import requests
from hypothesis import given, settings, strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

import proteomics_clock as pc  # noqa: E402

HEART = {
    "Intercept": 57.3605738332246, "BMP10": 2.27973275662933, "ITGB1BP2": -0.0908520855543949,
    "MYL4": 0.457942959463893, "NMRK2": -0.665021756397636, "NPPB": 1.1808019233325,
    "PXDNL": 0.0903662120817508, "TNNI3": 0.319165207046515,
}


def csv_text(coefs):
    return ",".join(f'"{k}"' for k in coefs) + "\n" + ",".join(repr(v) for v in coefs.values()) + "\n"


@pytest.fixture
def served(tmp_path, monkeypatch):
    """A coefficient cache holding Heart gen1 and gen2, and no way to reach the network."""
    monkeypatch.setenv("CLAWBIO_CACHE", str(tmp_path / "cache"))
    cache = tmp_path / "cache" / "proteomics-clock"
    cache.mkdir(parents=True)
    (cache / "Heart_gen1_fold1.csv").write_text(csv_text(HEART))
    (cache / "Heart_gen2_fold1.csv").write_text(csv_text({"NPPB": 0.5, "BMP10": 0.0, "TNNI3": 0.1}))

    def offline(*args, **kwargs):
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(pc.requests, "get", offline)
    return cache


def run(tmp_path, frame, **kwargs):
    source = tmp_path / "npx.csv"
    frame.to_csv(source, index=False)
    options = dict(organs=["Heart"], generation="gen1", fold=1, convert_mortality_to_years=True,
                   age_column="age", verbose=False, input_path=source)
    out = tmp_path / "out"
    result = pc.run_analysis(out, **{**options, **kwargs})
    return result, out


def test_heart_age_from_the_published_coefficients(served, tmp_path):
    """All proteins 0 gives the intercept, 57.36; NPPB = 2 and BMP10 = 1 add 2 x 1.1808 + 2.2797 = 4.64."""
    frame = pd.DataFrame(0.0, index=[0, 1], columns=[p for p in HEART if p != "Intercept"])
    frame.loc[1, ["NPPB", "BMP10"]] = [2, 1]
    frame.insert(0, "sample_id", ["a", "b"])
    _, out = run(tmp_path, frame)
    ages = pd.read_csv(out / "tables" / "predictions_gen1.csv")["Heart"]
    assert ages.tolist() == pytest.approx([57.36, 62.00], abs=0.005)


def test_missing_value_is_ignored_not_spread_to_the_sample(served, tmp_path):
    """organAging README: "we ignored missing values when applying our models to external datasets".

    One blank protein made the whole sample's age NaN, and the sample vanished from the summary.
    """
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0], "BMP10": [np.nan], "TNNI3": [0.0]})
    result, out = run(tmp_path, frame)
    assert pd.read_csv(out / "tables" / "predictions_gen1.csv")["Heart"][0] == pytest.approx(57.3606 + 1.1808, abs=1e-3)
    assert any("missing value" in w for w in result["warnings"])


def test_sample_with_no_measured_model_protein_gets_no_age(served, tmp_path):
    """Otherwise sample b would be given the intercept, about 57, as its age."""
    frame = pd.DataFrame({"sample_id": ["a", "b"], "NPPB": [1.0, np.nan], "BMP10": [0.0, np.nan]})
    _, out = run(tmp_path, frame)
    assert pd.read_csv(out / "tables" / "predictions_gen1.csv")["Heart"].isna().tolist() == [False, True]


def test_zero_weight_proteins_do_not_make_a_prediction():
    """A Cox model whose only measured protein has weight 0 returned hazard 0 = 57.29 years."""
    frame = pd.DataFrame({"sample_id": ["a"], "BMP10": [3.0]})
    predictions, _ = pc.predict_organ_ages(frame, {"Heart_gen2": {"NPPB": 0.5, "BMP10": 0.0}}, ["Heart"], "gen2")
    assert predictions["Heart"].isna().all()


def test_coverage_counts_only_proteins_that_carry_weight(served, tmp_path):
    """gen2 above has two nonzero weights (NPPB, TNNI3); the file has NPPB: 1 of 2 = 50%."""
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0], "BMP10": [0.0]})
    _, out = run(tmp_path, frame, generation="gen2")
    row = pd.read_csv(out / "tables" / "coverage.csv").iloc[0]
    assert (row["n_weighted_proteins"], row["n_measured"], row["coverage_percent"]) == (2, 1, 50.0)
    # Heart gen1: 1 of 7 weighted proteins would be 14%, which must carry a warning.
    (tmp_path / "gen1").mkdir()
    result, _ = run(tmp_path / "gen1", frame[["sample_id", "NPPB"]])
    assert any("Heart gen1" in w and "14%" in w for w in result["warnings"])


def test_gen2_years_and_hazard_are_labelled(served, tmp_path):
    """organAging README: hazard 0 is the mean age, 57.29426. NPPB = 1 adds 0.5 / 0.0897861 = 5.57 years."""
    frame = pd.DataFrame({"sample_id": ["a", "b"], "NPPB": [0.0, 1.0], "BMP10": 0.0, "TNNI3": 0.0})
    _, out = run(tmp_path, frame, generation="gen2")
    assert pd.read_csv(out / "tables" / "predictions_gen2.csv")["Heart"].tolist() == pytest.approx([57.29, 62.86], abs=0.01)
    (tmp_path / "raw").mkdir()
    _, raw = run(tmp_path / "raw", frame, generation="gen2", convert_mortality_to_years=False)
    assert pd.read_csv(raw / "tables" / "predictions_gen2.csv")["Heart"].tolist() == [0.0, 0.5]
    report = (raw / "report.md").read_text()
    assert "| Heart | gen2 | log hazard |" in report and "converted to years" not in report


def test_age_gap_and_residual(served, tmp_path):
    """Predicted = 57.36 + 1.1808 x NPPB. Gap for age 50 at NPPB 0 is +7.36; residuals sum to 0."""
    ages = [50, 55, 60, 65, 70, 50, 55, 60, 65, 70]
    frame = pd.DataFrame({"sample_id": range(10), "age": ages, "NPPB": [0.0] * 5 + [2.0] * 5})
    _, out = run(tmp_path, frame)
    table = pd.read_csv(out / "tables" / "age_gap.csv")
    assert table["gap_years"][0] == pytest.approx(7.36, abs=0.005)
    # Two flat groups 2.3616 apart: a regression on age leaves -1.18 and +1.18.
    assert table["residual_years"].tolist() == pytest.approx([-1.1808] * 5 + [1.1808] * 5, abs=1e-3)


# --- input ------------------------------------------------------------------------------------

def test_centred_npx_is_not_called_wrong_and_uncentred_npx_is():
    """Olink Explore NPX is centred per plate at a median of 0 (olink.com/faq/data-normalization),
    and every gen1 intercept is close to the UK Biobank mean age of 57.29, which is only possible if
    the training NPX averaged about 0. The old check warned about centred data and passed NPX near 3,
    which adds years to every sample."""
    rng = np.random.default_rng(1)
    explore = pd.DataFrame(rng.normal(0, 0.6, (30, 8)), columns=list("ABCDEFGH"))
    assert pc.assess_input_npx_scale(explore) == []
    assert any("not centred" in w for w in pc.assess_input_npx_scale(explore + 3))


def test_z_scores_are_flagged_whatever_the_age_column_says():
    rng = np.random.default_rng(1)
    raw = pd.DataFrame(rng.normal(0, 0.6, (30, 8)), columns=list("ABCDEFGH"))
    z = (raw - raw.mean()) / raw.std()
    assert any("z-score" in w for w in pc.assess_input_npx_scale(z.assign(age=60, sex=1)))


def test_long_olink_export_is_refused(served, tmp_path):
    """NPX Explore exports one row per sample and assay, not one row per sample."""
    frame = pd.DataFrame({"SampleID": ["a", "a"], "Assay": ["NPPB", "BMP10"], "NPX": [0.1, 0.2]})
    with pytest.raises(ValueError, match="long format"):
        run(tmp_path, frame)


def test_table_with_no_clock_protein_is_refused(served, tmp_path):
    with pytest.raises(ValueError, match="None of the proteins"):
        run(tmp_path, pd.DataFrame({"sample_id": ["a"], "OID20001": [0.1]}))


def test_text_in_a_protein_column_names_the_column(served, tmp_path):
    with pytest.raises(ValueError, match="NPPB"):
        run(tmp_path, pd.DataFrame({"sample_id": ["a", "b"], "NPPB": ["<LOD", "0.2"]}))


@pytest.mark.parametrize("given, expected", [("heart, KIDNEY", ["Heart", "Kidney"]), ("multi-organ", ["Multi-organ"])])
def test_organ_names_ignore_case(given, expected):
    """`heart` was a 404 on GitHub and the organ was dropped without a word."""
    assert pc.parse_organ_list(given) == expected


@pytest.mark.parametrize("name", ["Hart", "Bladder"])
def test_unknown_organ_is_refused(name):
    with pytest.raises(ValueError, match=name):
        pc.parse_organ_list(name)


@given(npx=st.lists(st.floats(-5, 5) | st.just(float("nan")), min_size=2, max_size=2))
@settings(deadline=None)
def test_no_measurement_never_gives_an_age(npx):
    frame = pd.DataFrame([["a", *npx]], columns=["sample_id", "NPPB", "BMP10"])
    predictions, _ = pc.predict_organ_ages(frame, {"Heart_gen1": HEART}, ["Heart"], "gen1")
    assert predictions["Heart"].isna()[0] == all(np.isnan(npx))


# --- failures and files -----------------------------------------------------------------------

def test_unreachable_coefficients_stop_the_run_and_write_nothing(served, tmp_path):
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0]})
    with pytest.raises(RuntimeError, match="Kidney.*No organ age was computed"):
        run(tmp_path, frame, organs=["Heart", "Kidney"])
    assert not (tmp_path / "out").exists()


def test_cli_error_is_a_message_not_a_traceback(tmp_path):
    source = tmp_path / "x.csv"
    source.write_text("sample_id,NPPB\na,1\n")
    done = subprocess.run([sys.executable, pc.__file__, "--input", str(source), "--organs", "Hart",
                           "--output", str(tmp_path / "out")], capture_output=True, text=True, timeout=120)
    assert done.returncode != 0 and "Hart" in done.stderr and "Traceback" not in done.stderr


def test_result_json_and_report_do_not_hold_the_input_folder(served, tmp_path):
    """AGENTS.md, Code Style: every skill returns result.json, and neither file has an absolute input path."""
    _, out = run(tmp_path, pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0]}))
    assert json.loads((out / "result.json").read_text())["input"] == "npx.csv"
    for name in ("report.md", "result.json"):
        assert str(tmp_path) not in (out / name).read_text()
