"""Hand-worked breakdowns of the Goeminne 2025 clocks, with no network.

Coefficients are the first fold of organAging commit 5147b03
(data/output_Python/instance_0/chronological_models/Heart_coefs_GTEx_4x_FC.csv, read 2026-12-23),
rounded to four decimals.
"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import requests
from hypothesis import given, settings, strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

import organ_aging_studio as studio  # noqa: E402
import proteomics_clock as pc  # noqa: E402

HEART = {"Intercept": 57.3606, "BMP10": 2.2797, "ITGB1BP2": -0.0909, "MYL4": 0.4579,
         "NMRK2": -0.6650, "NPPB": 1.1808, "PXDNL": 0.0904, "TNNI3": 0.3192}
GEN2 = {"NPPB": 0.5, "TNNI3": -0.1}


@pytest.fixture
def offline(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAWBIO_CACHE", str(tmp_path / "cache"))
    cache = tmp_path / "cache" / "proteomics-clock"
    cache.mkdir(parents=True)
    for gen, coefs in (("gen1", HEART), ("gen2", GEN2)):
        (cache / f"Heart_{gen}_fold1.csv").write_text(
            ",".join(coefs) + "\n" + ",".join(map(str, coefs.values())) + "\n")
    (cache / "Liver_gen1_fold1.csv").write_text("Intercept,ALB,APOA1\n57.61,1.0,2.0\n")

    def no_network(*args, **kwargs):
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(pc.requests, "get", no_network)


def run(tmp_path, frame, **kwargs):
    source = tmp_path / "npx.csv"
    frame.to_csv(source, index=False)
    out = tmp_path / "out"
    result = studio.run_studio(input_path=source, output_dir=out, **{"organs": ["Heart"], **kwargs})
    return result, out, (out / "report.md").read_text(encoding="utf-8")


def test_contributions_and_intercept_add_up_to_the_age(offline, tmp_path):
    """57.3606 + 2 x 1.1808 + 1 x 2.2797 - 3 x 0.6650 = 60.0069; minus age 55 = +5.01."""
    frame = pd.DataFrame({"sample_id": ["a"], "age": [55], "NPPB": [2.0], "BMP10": [1.0], "NMRK2": [3.0]})
    result, out, report = run(tmp_path, frame)
    heart = result["samples"][0]["organs"]["Heart"]
    assert heart["predicted_age_years"] == 60.01 and heart["age_delta_years"] == 5.01
    table = pd.read_csv(out / "tables" / "protein_contributions.csv").set_index("protein")["contribution"]
    assert table.to_dict() == pytest.approx({"NPPB": 2.3616, "BMP10": 2.2797, "NMRK2": -1.995}, abs=1e-3)
    # The user asks which protein drives it: NPPB here, although BMP10 has the larger coefficient.
    assert report.index("| NPPB |") < report.index("| BMP10 |") < report.index("| NMRK2 |")


def test_organ_with_no_measured_protein_gets_no_age(offline, tmp_path):
    """Liver with 0 of 2 proteins was reported as 57.6 years, which is only the model's intercept."""
    frame = pd.DataFrame({"sample_id": ["a"], "age": [40], "NPPB": [0.0]})
    result, _, report = run(tmp_path, frame, organs=["Heart", "Liver"])
    liver = result["samples"][0]["organs"]["Liver"]
    assert liver["predicted_age_years"] is None and liver["age_delta_years"] is None
    assert "57.6" not in report and "| Liver | no prediction |" in report
    # "is_partial_prediction: true" beside a null age reads as "most of it" when there is nothing:
    # one eval trial gave the liver an age anyway. result.json now says so in words.
    assert liver["prediction_status"] == "none"
    assert "no liver age" in liver["why_no_prediction"]
    assert result["organs_without_a_prediction"] == [
        {"sample_id": "a", "organ": "Liver", "why": liver["why_no_prediction"]}
    ]
    assert any("No age was computed for Liver" in w for w in result["warnings"])
    # The intercept was the only age-shaped number in the block, and eval replies added it to the
    # person's age and announced a liver "about 9 years older".
    assert "intercept" not in liver and "intercept_withheld" in liver
    assert "No age exists for Liver" in report
    assert "do not say whether those organs are older or younger" in report


def test_missing_value_is_ignored_and_counted(offline, tmp_path):
    """organAging README: "we ignored missing values". It gave NaN, which is not even valid JSON."""
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0], "BMP10": [None], "TNNI3": [0.0]})
    result, out, _ = run(tmp_path, frame)
    heart = result["samples"][0]["organs"]["Heart"]
    assert heart["predicted_age_years"] == round(57.3606 + 1.1808, 2) and heart["n_proteins_used"] == 2

    def refuse(token):
        raise AssertionError(f"{token} is not JSON")

    json.loads((out / "result.json").read_text(), parse_constant=refuse)


def test_gen2_contributions_are_log_hazard_not_years(offline, tmp_path):
    """NPPB 1 x 0.5 = 0.5 log hazard; 57.29426 + 0.5 / 0.0897860500778604 = 62.86 years."""
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0], "TNNI3": [0.0]})
    result, out, report = run(tmp_path, frame, generation="gen2")
    assert result["samples"][0]["organs"]["Heart"]["predicted_age_years"] == 62.86
    assert set(pd.read_csv(out / "tables" / "protein_contributions.csv")["unit"]) == {"log hazard"}
    assert "predicted_age = intercept +" not in report and "0.0898" in report


def test_top_n_reports_what_it_left_out(offline, tmp_path):
    """Top 1 by |coefficient| of the 3 measured is BMP10: 57.3606 + 2.2797 = 59.64."""
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0], "BMP10": [1.0], "TNNI3": [1.0]})
    result, _, report = run(tmp_path, frame, top_n=1)
    heart = result["samples"][0]["organs"]["Heart"]
    assert heart["predicted_age_years"] == 59.64
    assert (heart["n_proteins_used"], heart["n_proteins_available"], heart["n_proteins_in_model"]) == (1, 3, 7)
    assert "filtered partial-model" in report


@pytest.mark.parametrize("bad", [{"top_n": 0}, {"top_n": -3}, {"min_abs_coef": -1.0}])
def test_meaningless_filters_are_refused(offline, tmp_path, bad):
    """`--top-n 0` was ignored and the full model came back."""
    with pytest.raises(ValueError, match="top-n|min-abs-coef"):
        run(tmp_path, pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0]}), **bad)


def test_existing_report_is_not_overwritten(offline, tmp_path):
    frame = pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0]})
    run(tmp_path, frame)
    with pytest.raises(FileExistsError):
        run(tmp_path, frame)


def test_outputs_do_not_hold_the_input_folder(offline, tmp_path):
    _, out, report = run(tmp_path, pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0]}))
    assert str(tmp_path) not in report + (out / "result.json").read_text()


def test_unreachable_coefficients_stop_the_run(offline, tmp_path):
    with pytest.raises(RuntimeError, match="No organ age was computed"):
        run(tmp_path, pd.DataFrame({"sample_id": ["a"], "NPPB": [1.0]}), organs=["Kidney"])
    assert not (tmp_path / "out").exists()


def test_cli_error_is_a_message(tmp_path):
    source = tmp_path / "x.csv"
    source.write_text("sample_id,NPPB\na,1\n")
    done = subprocess.run([sys.executable, studio.__file__, "--input", str(source), "--organs", "Hart",
                           "--output", str(tmp_path / "out")], capture_output=True, text=True, timeout=120)
    assert done.returncode != 0 and "Hart" in done.stderr and "Traceback" not in done.stderr


@given(st.dictionaries(st.sampled_from(sorted(set(HEART) - {"Intercept"})), st.floats(-4, 4), min_size=1))
@settings(deadline=None)
def test_breakdown_always_sums_to_the_prediction(npx):
    result = studio.compute_organ_age(pd.Series(npx), HEART, generation="gen1")
    total = result["intercept"] + sum(row["contribution"] for row in result["contributions"])
    assert total == pytest.approx(result["predicted_age_years"], abs=0.01)
