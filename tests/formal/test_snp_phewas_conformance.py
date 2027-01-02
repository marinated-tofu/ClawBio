"""Check snp-phewas against the Lean model of its replication verdicts.

formal/lean/ClawBio/Phewas/ holds a Lean mirror of `cell_signal`, `verdict`,
`three_way`, `classify_pairs`, `snp_phewas_orient.orient`/`.apply` and the block
of `snp_phewas_lookup._row` that puts a source record on the Open Targets effect
allele. Rules.lean proves the rules the mirror keeps, and
formal/snp-phewas/expected.generated.json carries every input of the six
modelled spaces with the decision expected for it.

The file is written by formal/scripts/export_snp_phewas.py, which derives the
statuses, the no-comparison priority order and the strand-ambiguous allele pairs
from the shipped code and restates the decision independently of both the skill
and the model, and is checked against the Lean model by `lake env lean --run
../scripts/snp_phewas_table.lean --check`. This test replays every row against
the real functions, comparing every field of the answer. It needs no Lean, so CI
runs it on every PR. See formal/README.md.

Units: a −log10 p in the table is a whole number of hundredths and is handed to
the Python as the exact decimal it stands for; an effect size is a whole number
of abstract thousandths. The significance threshold of the model is a −log10 p
of 1.30, so the alpha the real `cell_signal` is given is `10 ** -1.30` — the same
question, since `x ↦ 10 ** -x` is strictly decreasing. The Bonferroni arithmetic
that produces a real alpha is outside the model; see the module header.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / "skills" / "snp-phewas"
EXPECTED = ROOT / "formal" / "snp-phewas" / "expected.generated.json"

SIG_THRESHOLD = 130


def load(name: str):
    if str(SKILL_DIR) not in sys.path:
        sys.path.insert(0, str(SKILL_DIR))
    spec = importlib.util.spec_from_file_location(name, SKILL_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


S = load("snp_phewas_schema")
O = load("snp_phewas_orient")
R = load("snp_phewas_replication")
V = load("snp_phewas_variant")
SRC = load("snp_phewas_sources")
CAT = load("snp_phewas_catalog")
LOOKUP = load("snp_phewas_lookup")

ALPHA = 10.0 ** -float(Decimal(SIG_THRESHOLD) / 100)

ROWS = json.loads(EXPECTED.read_text(encoding="utf-8"))
CELL_ROWS = [r for r in ROWS if r["space"] == "cell"]
VERDICT_ROWS = [r for r in ROWS if r["space"] == "verdict"]
THREE_WAY_ROWS = [r for r in ROWS if r["space"] == "three_way"]
ORIENTATION_ROWS = [r for r in ROWS if r["space"] == "orientation"]
ORIENTED_ROWS = [r for r in ROWS if r["space"] == "oriented"]
PAIRS_ROWS = [r for r in ROWS if r["space"] == "pairs"]


def neglog(hundredths: int | None) -> float | None:
    """A −log10 p in hundredths, as the exact decimal it stands for."""
    return None if hundredths is None else float(Decimal(hundredths) / 100)


def beta_of(thousandths: int | None) -> float | None:
    return None if thousandths is None else float(Decimal(thousandths) / 1000)


def outcome_row(status: str, neglog10_p_hundredths: int | None, beta_thousandths: int | None):
    """An `OutcomeRow` carrying only what `cell_signal` and `_missing_kind` read."""
    return S.OutcomeRow(
        dataset_id="d", dataset_release="r", outcome_id="o", outcome_label="l",
        outcome_category_native="c", outcome_kind="binary", n_cases=None, n_controls=None,
        n_total=None, variant_id_grch38="1_1_C_T", variant_id_native="1:1", rs_id="rs1",
        effect_allele="T", other_allele="C", status=status,
        neglog10_p=neglog(neglog10_p_hundredths), beta=beta_of(beta_thousandths),
    )


def signal_json(sig) -> dict:
    """A real `CellSignal`, in the four fields the table flattens it to."""
    return {"tested": sig.tested, "significant": sig.significant, "sign": sig.sign,
            "missing": sig.missing}


def signal_from(row: dict, prefix: str = ""):
    """`cell_signal` for one of a verdict row's cells, from its recorded witness."""
    return R.cell_signal(
        outcome_row(row[prefix + "status"], row[prefix + "neglog10_p_hundredths"],
                    row[prefix + "beta"]),
        ALPHA,
    )


def test_the_table_covers_every_space():
    assert len(CELL_ROWS) == 313
    assert len(VERDICT_ROWS) == 81
    assert len(THREE_WAY_ROWS) == 729
    assert len(ORIENTATION_ROWS) == 256
    assert len(ORIENTED_ROWS) == 520
    assert len(PAIRS_ROWS) == 8
    assert len(ROWS) == 1907


def test_the_threshold_alpha_puts_the_boundary_where_the_model_does():
    """The model's `neglog10_p > 130` and the code's `p < alpha` are one question."""
    below = R.cell_signal(outcome_row(S.ST_OK, SIG_THRESHOLD - 1, 1000), ALPHA)
    at = R.cell_signal(outcome_row(S.ST_OK, SIG_THRESHOLD, 1000), ALPHA)
    above = R.cell_signal(outcome_row(S.ST_OK, SIG_THRESHOLD + 1, 1000), ALPHA)
    assert (below.significant, at.significant, above.significant) == (False, False, True)


@pytest.mark.parametrize("row", CELL_ROWS, ids=lambda r: f"{r['status']}/{r['neglog10_p_hundredths']}/{r['beta']}")
def test_every_cell_gets_the_signal_the_table_expects(row):
    cell = None if row["status"] is None else outcome_row(
        row["status"], row["neglog10_p_hundredths"], row["beta"])
    assert signal_json(R.cell_signal(cell, ALPHA)) == row["signal"]


@pytest.mark.parametrize("row", VERDICT_ROWS, ids=lambda r: f"{r['a']['missing'] or r['a']}-{r['b']['missing'] or r['b']}")
def test_every_pair_of_cells_gets_the_verdict_the_table_expects(row):
    a, b = signal_from(row, "a_"), signal_from(row, "b_")
    assert signal_json(a) == row["a"]
    assert signal_json(b) == row["b"]
    assert R.verdict(a, b) == row["verdict"]


@pytest.mark.parametrize("row", THREE_WAY_ROWS, ids=lambda r: str(r["statuses"]) + str(r["neglog10_p_hundredths"]) + str(r["betas"]))
def test_every_triple_of_cells_gets_the_class_the_table_expects(row):
    cells = [
        R.cell_signal(outcome_row(st, q, b), ALPHA)
        for st, q, b in zip(row["statuses"], row["neglog10_p_hundredths"], row["betas"])
    ]
    for got, want in zip(cells, (row["a"], row["b"], row["c"])):
        assert signal_json(got) == want
    cls, pair = R.three_way(*cells)
    assert cls == row["three_way"]
    assert (None if pair is None else list(pair)) == row["three_way_pair"]


@pytest.mark.parametrize("row", ORIENTATION_ROWS, ids=lambda r: f"{r['src_ref']}{r['src_alt']}-{r['tgt_ref']}{r['tgt_alt']}")
def test_every_allele_quadruple_orients_the_way_the_table_expects(row):
    o = O.orient(row["src_ref"], row["src_alt"], row["tgt_ref"], row["tgt_alt"])
    assert o.matches == row["matches"]
    assert o.flip == row["flip"]
    assert o.palindromic == row["palindromic"]
    assert bool(o.withheld_reason) == row["withheld"]
    if row["withheld"]:
        assert o.withheld_reason == S.WITHHELD_PALINDROMIC_ORDER


DATASET = CAT.DatasetSpec(
    dataset_id="d", family="f", ancestry="EUR", label="l", default=True, release="r",
    build="GRCh38", reference_anchored=True, license="lic", license_verdict="ok",
    license_verified="2026-01-01", attribution="a",
)
OUTCOME = CAT.OutcomeSpec(
    dataset_id="d", outcome_id="o", outcome_label="l", outcome_category_native="c",
    outcome_kind="binary", trait_type=None, n_cases=None, n_controls=None, filename=None,
)


def built_row(row: dict):
    """The real `snp_phewas_lookup._row` for one oriented-row input."""
    target = V.Placement(build="GRCh38", chrom="1", pos=1, ref=row["tgt_ref"],
                         alt=row["tgt_alt"])
    variant = V.ResolvedVariant(query="1:1", grch38=target, rs_id="rs1", resolution_note="n")
    rec = SRC.RawRecord(
        status=row["source_status"], src_ref=row["src_ref"], src_alt=row["src_alt"],
        beta=beta_of(row["source_beta"]), neglog10_p=neglog(SIG_THRESHOLD + 1),
        variant_id_native="1:1",
        direction_withheld="source could not orient" if row["source_direction_withheld"]
        else None,
    )
    return LOOKUP._row(DATASET, OUTCOME, variant, target, rec)


@pytest.mark.parametrize("row", ORIENTED_ROWS, ids=lambda r: f"{r['src_ref']}{r['src_alt']}-{r['tgt_ref']}{r['tgt_alt']}-{r['source_status']}-{r['source_beta']}-{int(r['source_direction_withheld'])}")
def test_every_oriented_record_lands_where_the_table_expects(row):
    got = built_row(row)
    assert got.status == row["status"]
    assert got.beta == beta_of(row["beta"])
    assert got.neglog10_p == neglog(row["neglog10_p_hundredths"])
    assert bool(got.allele_flip_applied) == row["flip_applied"]
    assert bool(got.direction_withheld_reason) == row["direction_withheld"]
    assert signal_json(R.cell_signal(got, ALPHA)) == row["signal"]


@pytest.mark.parametrize("row", PAIRS_ROWS, ids=lambda r: f"{int(r['overlap_ab'])}{int(r['overlap_ac'])}{int(r['overlap_bc'])}")
def test_every_overlap_pattern_partitions_the_pairs_the_way_the_table_expects(row):
    shared = {("a", "b"): row["overlap_ab"], ("a", "c"): row["overlap_ac"],
              ("b", "c"): row["overlap_bc"]}
    classes = R.classify_pairs(
        ["a", "b", "c"],
        overlap=lambda x, y: "they share participants" if shared[(x, y)] else None,
        ancestry_differs=lambda x, y: False,
    )
    assert [list(p) for p in classes.compared] == row["compared"]
    assert [list(p) for p in sorted(classes.excluded)] == row["excluded"]
    assert bool(classes.excluded) == row["three_way_withheld"]
