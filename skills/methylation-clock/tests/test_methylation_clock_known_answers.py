"""Answers worked out by hand or from PyAging's published source, not from this skill's output.

PyAging downloads its weights and is an optional dependency, so predictions run through a small
stand-in that follows the rules read in the PyAging 0.5.7 source (PyPI wheel, read 2026-12-23):
`preprocess/_preprocess_utils.py` imputes with keep_empty_features=True, and
`predict/_pred_utils.py` gives absent features the clock's reference value and records
`<clock>_percent_na` and `<clock>_missing_features`.
"""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st
from sklearn.impute import KNNImputer, SimpleImputer

sys.path.insert(0, str(Path(__file__).parent.parent))

import methylation_clock as clock  # noqa: E402

SCRIPT = Path(clock.__file__)

# A two-CpG linear clock: age = 100 * cg00000001 + 10 * cg00000002, reference beta 0.5 for both.
FEATURES = ["cg00000001", "cg00000002"]
WEIGHTS = np.array([100.0, 10.0])
REFERENCE = np.array([0.5, 0.5])


def fake_pyaging(features=FEATURES, weights=WEIGHTS, reference=REFERENCE):
    def df_to_adata(df, metadata_cols, imputer_strategy, verbose):
        if imputer_strategy not in ("mean", "median", "constant", "knn"):
            raise ValueError(f"Invalid imputer strategy: {imputer_strategy}")
        x = df.drop(columns=metadata_cols)
        imputer = (KNNImputer(keep_empty_features=True) if imputer_strategy == "knn"
                   else SimpleImputer(strategy=imputer_strategy, keep_empty_features=True))
        x = pd.DataFrame(imputer.fit_transform(x.astype(float)), index=x.index, columns=x.columns)
        return SimpleNamespace(x=x, obs=df.loc[:, metadata_cols].copy(), uns={})

    def predict_age(adata, clocks, verbose):
        for name in [c.lower() for c in clocks]:
            if name == "notproduced":
                continue
            missing = [f for f in features if f not in adata.x.columns]
            if len(missing) == len(features):
                raise NameError("Every single feature is missing")
            filled = pd.DataFrame({f: adata.x[f] if f in adata.x else r for f, r in zip(features, reference)},
                                  index=adata.x.index)
            adata.obs[name] = filled.to_numpy() @ weights
            adata.uns[f"{name}_percent_na"] = 100 * len(missing) / len(features)
            adata.uns[f"{name}_missing_features"] = missing

    return SimpleNamespace(
        pp=SimpleNamespace(df_to_adata=df_to_adata,
                           epicv2_probe_aggregation=lambda df, verbose: df.T.groupby(
                               [c.split("_")[0] for c in df.columns], sort=False).mean().T),
        pred=SimpleNamespace(predict_age=predict_age),
    )


def run(tmp_path, monkeypatch, frame, clocks=("Horvath2013",), pya=None, name="in.csv", **kwargs):
    monkeypatch.setattr(clock, "pya", pya or fake_pyaging())
    source = tmp_path / name
    if name.endswith(".pkl"):
        frame.to_pickle(source)
    else:
        frame.to_csv(source, index=False)
    out = tmp_path / "out"
    result = clock.run_analysis(out, list(clocks), clock.parse_metadata_cols(kwargs.pop("metadata_cols", None)),
                                kwargs.pop("imputer", "knn"), False, input_path=source, **kwargs)
    return result, pd.read_csv(out / "tables" / "predictions.csv"), (out / "report.md").read_text()


# --- predictions -----------------------------------------------------------------------------

def test_prediction_table_holds_the_hand_computed_value(tmp_path, monkeypatch):
    """100 x 0.3 + 10 x 0.4 = 34; 100 x 0.6 + 10 x 0.5 = 65."""
    frame = pd.DataFrame({"sample_id": ["a", "b"], "cg00000001": [0.3, 0.6], "cg00000002": [0.4, 0.5]})
    result, table, _ = run(tmp_path, monkeypatch, frame)
    assert table["horvath2013"].tolist() == pytest.approx([34, 65])
    assert result["percent_missing_features"] == {"horvath2013": 0.0} and result["warnings"] == []


@pytest.mark.parametrize("imputer", ["knn", "mean", "median"])
def test_probe_that_failed_in_every_sample_uses_the_reference_not_zero(tmp_path, monkeypatch, imputer):
    """A one-sample file with cg00000001 = NA. Reference value: 100 x 0.5 + 10 x 0.4 = 54.

    PyAging imputes a column with no data to 0 (keep_empty_features=True), which gave
    100 x 0 + 10 x 0.4 = 4 years and "no missing features".
    """
    frame = pd.DataFrame({"sample_id": ["a"], "cg00000001": [np.nan], "cg00000002": [0.4]})
    result, table, report = run(tmp_path, monkeypatch, frame, imputer=imputer)
    assert table["horvath2013"].tolist() == pytest.approx([54])
    assert result["percent_missing_features"] == {"horvath2013": 50.0}
    assert "50.0% of the clock's inputs" in report
    missing = pd.read_csv(tmp_path / "out" / "tables" / "missing_features.csv")
    assert missing["feature"].tolist() == ["cg00000001"]


def test_unknown_sex_everywhere_is_not_scored_as_male(tmp_path, monkeypatch):
    """`female` with no known value went to PyAging as a column of NaN and came back 0 (male)."""
    frame = pd.DataFrame({"sample_id": ["a"], "sex": ["unknown"], "cg00000001": [0.3]})
    pya = fake_pyaging(["cg00000001", "female"], np.array([100.0, 8.0]), np.array([0.5, 0.5]))
    result, table, _ = run(tmp_path, monkeypatch, frame, pya=pya)
    assert table["horvath2013"].tolist() == pytest.approx([100 * 0.3 + 8 * 0.5])
    assert any("female was missing" in w for w in result["warnings"])


def test_mostly_missing_clock_is_flagged(tmp_path, monkeypatch):
    """1 of 4 CpGs present = 75% filled in."""
    features = [f"cg0000000{i}" for i in range(1, 5)]
    pya = fake_pyaging(features, np.ones(4), np.full(4, 0.5))
    frame = pd.DataFrame({"sample_id": ["a"], "cg00000001": [0.3]})
    result, _, report = run(tmp_path, monkeypatch, frame, pya=pya)
    assert result["percent_missing_features"] == {"horvath2013": 75.0}
    assert "75.0% of the clock's inputs are not in this file" in report and "## Warnings" in report


def test_clock_without_output_is_named(tmp_path, monkeypatch):
    frame = pd.DataFrame({"sample_id": ["a"], "cg00000001": [0.3]})
    result, _, report = run(tmp_path, monkeypatch, frame, clocks=("Horvath2013", "NotProduced"))
    assert "No prediction was produced for: NotProduced." in result["warnings"]
    assert "No prediction was produced for: NotProduced." in report


def test_pickle_with_a_named_index_keeps_its_sample_ids(tmp_path, monkeypatch):
    """A named index raised KeyError: 'sample_id' after the whole prediction had run."""
    frame = pd.DataFrame({"cg00000001": [0.3]}, index=pd.Index(["GSM1"], name="geo_accession"))
    _, table, _ = run(tmp_path, monkeypatch, frame, name="in.pkl")
    assert table["sample_id"].tolist() == ["GSM1"]


def test_outputs_do_not_hold_the_input_folder(tmp_path, monkeypatch):
    """AGENTS.md, Code Style: reports and result.json must not contain an absolute input path."""
    frame = pd.DataFrame({"sample_id": ["a"], "cg00000001": [0.3]})
    run(tmp_path, monkeypatch, frame)
    for name in ("report.md", "result.json"):
        assert str(tmp_path) not in (tmp_path / "out" / name).read_text(), name


@given(betas=st.lists(st.floats(0, 1) | st.just(float("nan")), min_size=1, max_size=6))
@settings(deadline=None)
def test_a_column_without_data_never_reaches_the_imputer(betas):
    frame = pd.DataFrame({"cg00000001": betas, "cg00000002": 0.5, "age": 40.0})
    kept = clock._drop_columns_without_data(frame)
    assert ("cg00000001" in kept) == any(not np.isnan(b) for b in betas)
    assert {"cg00000002", "age"} <= set(kept.columns)


# --- input checks ----------------------------------------------------------------------------

def test_sample_with_no_values_is_rejected():
    """KNN imputation would build sample b's age entirely from sample a."""
    frame = pd.DataFrame({"cg00000001": [0.3, np.nan], "cg00000002": [0.4, np.nan]}, index=["a", "b"])
    with pytest.raises(ValueError, match=r"No beta values at all for sample\(s\) \['b'\]"):
        clock._validate_methylation_frame(frame, [])


def test_probe_by_sample_table_says_to_transpose():
    """GEO series matrices and minfi's getBeta() put probes in rows."""
    frame = pd.DataFrame({"ID_REF": ["cg00000029", "cg00000108"], "GSM1": [0.2, 0.8]})
    with pytest.raises(ValueError, match="one row per sample.*Transpose"):
        clock._validate_methylation_frame(frame, [])


def test_extra_metadata_column_keeps_the_known_ones():
    """`--metadata-cols batch` dropped `gender` from the list, which then failed as undeclared."""
    assert clock.parse_metadata_cols("batch") == ["gender", "sex", "tissue_type", "dataset", "batch"]


def test_metadata_names_match_whatever_their_case():
    frame = pd.DataFrame({"Sex": ["F"], "Tissue_Type": ["blood"], "cg00000001": [0.3]})
    clock._validate_methylation_frame(frame, clock.parse_metadata_cols(None))


@pytest.mark.parametrize("age", [480, 18_250])
def test_age_in_months_or_days_is_rejected(age):
    """The longest verified human life is 122 years 164 days (Jeanne Calment, 1875-1997)."""
    frame = pd.DataFrame({"cg00000001": [0.3], "age": [age], "female": [1]})
    with pytest.raises(ValueError, match="years, not months or days"):
        clock._validate_clock_covariates(frame, ["GrimAge2"])


def test_disagreeing_sex_columns_are_rejected_and_gaps_are_filled():
    with pytest.raises(ValueError, match="disagree"):
        clock._ensure_female_column(pd.DataFrame({"gender": ["F"], "sex": ["M"]}))
    filled = clock._ensure_female_column(pd.DataFrame({"gender": ["", "M"], "sex": ["F", ""]}))
    assert filled["female"].tolist() == [1, 0]


def test_unlisted_geo_series_is_refused_before_any_download(tmp_path, monkeypatch):
    """GSE40279 (Hannum 2013) is real methylation data, but PyAging does not publish it."""
    def no_download(*args, **kwargs):
        raise AssertionError("must not download")

    monkeypatch.setattr(clock, "pya", SimpleNamespace(data=SimpleNamespace(download_example_data=no_download)))
    with pytest.raises(ValueError, match="GSE40279 is not one of the example datasets.*--input"):
        clock._resolve_geo_pickle("GSE40279", False, tmp_path / "out")
    assert not (tmp_path / "out").exists()


# --- command line ----------------------------------------------------------------------------

def cli(*args):
    # -c keeps PyAging out even where it is installed, so these are the same everywhere.
    code = ("import sys, runpy; sys.modules['pyaging'] = None; sys.argv = sys.argv[1:]; "
            "runpy.run_path(sys.argv[0], run_name='__main__')")
    return subprocess.run([sys.executable, "-c", code, str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True, timeout=180)


@pytest.fixture
def blood(tmp_path):
    path = tmp_path / "blood.csv"
    pd.DataFrame({"sample_id": ["a", "b"], "sex": ["F", "M"], "cg00000001": [0.3, None],
                  "cg00000002": [0.4, 0.9]}).to_csv(path, index=False)
    return path


def test_check_input_counts_and_names_clocks_that_cannot_run(tmp_path, blood):
    """2 samples x 2 probes with 1 blank = 3 observed. GrimAge needs an age column; Horvath does not."""
    done = cli("--input", blood, "--output", tmp_path / "out", "--check-input")
    assert done.returncode == 0, done.stderr
    result = json.loads((tmp_path / "out" / "result.json").read_text())
    qc = result["input_qc"]
    assert (qc["n_probe_columns"], qc["n_observed_values"], qc["n_missing_values"]) == (2, 3, 1)
    assert qc["max_missing_fraction_per_sample"] == 0.5
    assert result["predictions_made"] is False
    assert result["clock_covariates"]["Horvath2013"] == "inputs present"
    assert "age column" in result["clock_covariates"]["GrimAge2"]
    report = (tmp_path / "out" / "report.md").read_text()
    assert "No epigenetic age was computed" in report and clock.DISCLAIMER in report
    assert "--check-input" in (tmp_path / "out" / "reproducibility" / "commands.sh").read_text()


def test_without_pyaging_a_prediction_stops_and_writes_nothing(tmp_path, blood):
    done = cli("--input", blood, "--output", tmp_path / "out", "--clocks", "Horvath2013")
    assert done.returncode != 0 and "Traceback" not in done.stderr
    assert "No epigenetic age was computed" in done.stderr
    assert not (tmp_path / "out").exists()


def test_bad_scale_is_reported_even_without_pyaging(tmp_path):
    path = tmp_path / "percent.csv"
    pd.DataFrame({"sample_id": ["a"], "cg00000001": [61.0]}).to_csv(path, index=False)
    done = cli("--input", path, "--output", tmp_path / "out")
    assert done.returncode != 0 and "divide by 100" in done.stderr


def test_demo_cannot_be_combined_with_a_real_file(tmp_path, blood):
    """The demo silently won, so the user got synthetic numbers for their own file."""
    done = cli("--demo", "--input", blood, "--output", tmp_path / "out")
    assert done.returncode == 2 and "--demo" in done.stderr


def test_every_offered_imputer_is_one_pyaging_accepts():
    """PyAging 0.5.7 accepts mean, median, constant and knn; `most_frequent` always failed."""
    action = next(a for a in clock.build_parser()._actions if a.dest == "imputer_strategy")
    assert set(action.choices) <= {"mean", "median", "constant", "knn"}
