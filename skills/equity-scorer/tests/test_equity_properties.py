"""Hypothesis properties for the HEIM scoring maths in equity-scorer.

AGENTS.md asks for a property per computing skill, from this table:

| NaN, infinity and empty input never produce a confident result |
| More evidence in one direction never moves the result the other way |
| Output does not depend on input order |

The first row's own example is this skill's past defect: `min(1.0, nan)` is
`1.0`, so a population with no calls scored as perfect heterozygosity balance.
`compute_heterozygosity_balance` now filters NaN, and `test_nan_het_is_not_
confident` pins that. The properties below were written to look for siblings
of it, and three of them found one; those are the `xfail(strict=True)` tests at
the bottom, each with the failing input pinned with `@example` so a red run
repeats.

The integer-exact half of this work is in `formal/lean/ClawBio/Equity/`, which
proves the rules below over a bounded space rather than sampling it. NaN and
infinity have no counterpart in `Int`, so they are only ever checked here.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest
from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1] / "equity_scorer.py"
_spec = importlib.util.spec_from_file_location("equity_scorer_properties", SKILL)
E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E)

POPS = sorted(E.GLOBAL_PROPORTIONS)
LABELS = POPS + ["UNKNOWN", "unknown", "afr", "ZZZ"]

# Bounded st.floats never generates NaN or infinity, so they go in by hand.
HET = st.floats(0.0, 1.0) | st.just(float("nan")) | st.just(float("inf")) | st.just(float("-inf"))
FINITE_HET = st.floats(0.0, 1.0)

cohorts = st.dictionaries(
    st.sampled_from(LABELS), st.integers(0, 500), min_size=1, max_size=6
)


# ---------------------------------------------------------------------------
# Properties that hold
# ---------------------------------------------------------------------------

@given(het=st.dictionaries(st.sampled_from(LABELS), FINITE_HET, min_size=1, max_size=6))
def test_finite_het_balance_is_a_fraction(het):
    """The balance is documented as a 0-1 ratio, and stays one on real data."""
    hb = E.compute_heterozygosity_balance(het)
    assert 0.0 <= hb <= 1.0


@given(het=st.dictionaries(st.sampled_from(LABELS), st.just(float("nan")), min_size=1, max_size=6))
def test_nan_het_is_not_confident(het):
    """The defect AGENTS.md records: every population NaN must not score 1.0.

    This is the fix, pinned. `compute_heterozygosity_balance` filters NaN and
    returns 0.0 when nothing is left.
    """
    assert E.compute_heterozygosity_balance(het) == 0.0


def test_empty_het_is_not_confident():
    assert E.compute_heterozygosity_balance({}) == 0.0


@given(n=st.integers(0, 40), k=st.integers(0, 2000))
def test_fst_coverage_is_a_fraction(n, k):
    assert 0.0 <= E.compute_fst_coverage(n, k) <= 1.0


@given(pops=st.sets(st.sampled_from(LABELS), max_size=11))
def test_geographic_spread_is_a_fraction(pops):
    assert 0.0 <= E.compute_geographic_spread(pops) <= 1.0


@given(counts=cohorts)
def test_representation_index_is_a_fraction_or_none(counts):
    ri = E.compute_representation_index(counts)["representation_index"]
    assert ri is None or 0.0 <= ri <= 1.0


@given(counts=cohorts, het=st.dictionaries(st.sampled_from(LABELS), FINITE_HET, min_size=1, max_size=6),
       k=st.integers(0, 50))
@settings(deadline=None)
def test_score_stays_on_its_documented_scale(counts, het, k):
    """SKILL.md: "a composite 0-100 score"."""
    r = E.compute_heim_score(counts, het, k)
    assert 0.0 <= r["heim_score"] <= 100.0
    assert r["rating"] in {"Excellent", "Good", "Fair", "Poor", "Critical"}


@given(counts=cohorts, het=st.dictionaries(st.sampled_from(LABELS), FINITE_HET, min_size=1, max_size=6),
       k=st.integers(0, 50))
@settings(deadline=None)
def test_score_does_not_depend_on_key_order(counts, het, k):
    """`pop_counts` comes from a Counter over the VCF's sample order."""
    a = E.compute_heim_score(counts, het, k)
    b = E.compute_heim_score(
        dict(reversed(list(counts.items()))), dict(reversed(list(het.items()))), k
    )
    assert a["heim_score"] == b["heim_score"]
    assert a["rating"] == b["rating"]


@given(counts=cohorts, base=FINITE_HET, bump=st.floats(0.0, 1.0), k=st.integers(0, 50))
@settings(deadline=None)
def test_more_heterozygosity_never_lowers_the_score(counts, base, bump, k):
    """More evidence in one direction never moves the result the other way."""
    lo = {p: base for p in counts}
    hi = {p: min(1.0, base + bump) for p in counts}
    assert (
        E.compute_heim_score(counts, hi, k)["heim_score"]
        >= E.compute_heim_score(counts, lo, k)["heim_score"]
    )


@given(counts=cohorts, het=st.dictionaries(st.sampled_from(LABELS), FINITE_HET, min_size=1, max_size=6),
       k=st.integers(0, 20), more=st.integers(0, 20))
@settings(deadline=None)
def test_more_fst_pairs_never_lowers_the_score(counts, het, k, more):
    assert (
        E.compute_heim_score(counts, het, k + more)["heim_score"]
        >= E.compute_heim_score(counts, het, k)["heim_score"]
    )


@given(w=st.tuples(*[st.floats(0.0, 10.0)] * 4), counts=cohorts,
       het=st.dictionaries(st.sampled_from(LABELS), FINITE_HET, min_size=1, max_size=6))
@settings(deadline=None)
def test_weights_are_normalised_so_scale_is_fixed(w, counts, het):
    assume(sum(w) > 0)
    r = E.compute_heim_score(counts, het, 0, w)
    assert 0.0 <= r["heim_score"] <= 100.0
    assert math.isclose(sum(r["weights"].values()), 1.0, rel_tol=1e-9)


@given(w=st.tuples(*[st.floats(0.0, 1.0)] * 4))
def test_non_finite_or_negative_weights_are_rejected(w):
    bad = (float("nan"),) + w[1:]
    with pytest.raises(ValueError):
        E.compute_heim_score({"AFR": 10}, {"AFR": 0.3}, 0, bad)
    with pytest.raises(ValueError):
        E.compute_heim_score({"AFR": 10}, {"AFR": 0.3}, 0, (-1.0,) + w[1:])


# ---------------------------------------------------------------------------
# Properties that do not hold: defects, recorded rather than patched
# ---------------------------------------------------------------------------

@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 1: the unreliable-ancestry guard in compute_representation_index "
        "reads pop_counts.get('UNKNOWN', 0), so it only fires for that one "
        "spelling. A cohort labelled 'unknown' is handed a representation index "
        "of 0.74 and no warning, where 'UNKNOWN' gets None and a warning. "
        "Neither parse_ancestry_csv nor load_population_map normalises the case "
        "of a user-supplied label, so this is reachable from both pipelines."
    ),
)
@given(n=st.integers(1, 100))
@example(n=10)
def test_unknown_ancestry_is_flagged_whatever_its_case(n):
    for spelling in ("UNKNOWN", "Unknown", "unknown"):
        r = E.compute_representation_index({spelling: n})
        assert r["representation_index"] is None, spelling
        assert r["warning"] is not None, spelling


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 2: compute_geographic_spread upper-cases a label and "
        "compute_representation_index does not, so the letter case of a "
        "population label changes the published equity score. A cohort written "
        "afr/eur scores 47.1/100 where AFR/EUR scores 44.3/100."
    ),
)
@given(a=st.integers(1, 100), b=st.integers(1, 100))
@example(a=1, b=1)
@settings(deadline=None)
def test_label_case_does_not_change_the_score(a, b):
    upper = E.compute_heim_score({"AFR": a, "EUR": b}, {"AFR": 0.31, "EUR": 0.31}, 1)
    lower = E.compute_heim_score({"afr": a, "eur": b}, {"afr": 0.31, "eur": 0.31}, 1)
    assert upper["heim_score"] == lower["heim_score"]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 3: compute_representation_index takes its maximum deviation "
        "over the keys of GLOBAL_PROPORTIONS only, so samples from a population "
        "the table does not know never enter the deviation at all. A cohort with "
        "no representation of any global population floors at "
        "1 - max(GLOBAL_PROPORTIONS.values()) = 0.74, higher than the 0.17 a "
        "genuine all-African cohort earns."
    ),
)
@given(n=st.integers(1, 1000), label=st.sampled_from(["ZZZ", "British", "Han", "unknown"]))
@example(n=10, label="ZZZ")
def test_no_global_representation_means_no_representation_index(n, label):
    ri = E.compute_representation_index({label: n})["representation_index"]
    single = E.compute_representation_index({"AFR": n})["representation_index"]
    assert ri is None or ri <= single


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 4: compute_heterozygosity_balance filters np.isnan but not "
        "np.isinf, so the min(1.0, ...) swallow that AGENTS.md records as fixed "
        "is still reachable. {'AFR': inf} scores a perfect 1.0, and "
        "{'AFR': inf, 'EUR': -inf} has a NaN mean that min(1.0, nan) turns back "
        "into 1.0. A negative value escapes the documented 0-1 range downwards: "
        "{'AFR': -1.0} is -2.0."
    ),
)
@given(v=st.floats(1e300, 1e308))
@example(v=1e308)
def test_infinite_het_is_not_confident(v):
    assert E.compute_heterozygosity_balance({"AFR": float("inf")}) != 1.0
    assert E.compute_heterozygosity_balance(
        {"AFR": float("inf"), "EUR": float("-inf")}
    ) != 1.0
    assert 0.0 <= E.compute_heterozygosity_balance({"AFR": -1.0}) <= 1.0


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 5: a population whose samples all failed to genotype is dropped "
        "from the heterozygosity balance by the NaN filter and the score is "
        "computed as though that population had simply not been sampled, with no "
        "warning. One population with no calls beside one fully called sample "
        "still reports heterozygosity_balance 1.0, a perfect score."
    ),
)
@given(n=st.integers(1, 20))
@example(n=1)
@settings(deadline=None)
def test_a_population_with_no_calls_is_not_silently_dropped(n):
    het = {"AFR": float("nan"), "EUR": 0.6}
    assert E.compute_heterozygosity_balance(het) < 1.0


@pytest.mark.xfail(
    strict=True,
    reason=(
        "FINDING 6: a cohort with no samples at all still earns a score. "
        "compute_heim_score({'AFR': 0}, {'AFR': 1.0}, 0) is 27.9/100 'Poor': the "
        "representation index is correctly None, but geographic spread counts "
        "the label whatever its count (it is handed set(pop_counts.keys())) and "
        "heterozygosity balance takes the caller's number at face value."
    ),
)
def test_a_cohort_with_no_samples_is_not_scored():
    r = E.compute_heim_score({"AFR": 0}, {"AFR": 1.0}, 0)
    assert r["n_samples"] == 0
    assert r["heim_score"] == 0.0
