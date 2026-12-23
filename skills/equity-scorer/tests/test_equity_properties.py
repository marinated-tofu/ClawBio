"""Hypothesis properties for the HEIM scoring maths in equity-scorer.

AGENTS.md asks for a property per computing skill, from this table:

| NaN, infinity and empty input never produce a confident result |
| More evidence in one direction never moves the result the other way |
| Output does not depend on input order |

The first row's own example is this skill's past defect: `min(1.0, nan)` is
`1.0`, so a population with no calls scored as perfect heterozygosity balance.
The properties below were written to look for siblings of it and found five.
All five are fixed, and the tests that found them are still here, now green:

1. the unknown-ancestry guard only recognised the label `"UNKNOWN"`
2. the letter case of a label changed the score
3. ancestry in no reference table raised the representation index
4. `np.isinf` was not filtered, so the `min(1.0, ...)` swallow was still live
5. a population with no calls was dropped from the result without a trace

The integer-exact half of this work is in `formal/lean/ClawBio/Equity/`, which
proves these rules over a bounded space rather than sampling them. NaN,
infinity and out-of-range values have no counterpart in `Int`, so they are
only ever checked here.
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
# Reference labels, both spellings of unknown, a lower-case reference label and
# a label no table knows.
LABELS = POPS + ["UNKNOWN", "unknown", "afr", "ZZZ"]

# Expected heterozygosity runs from 0 to MAX_EXPECTED_HET; bounded st.floats
# never generates NaN or infinity, so they go in by hand.
HET = st.floats(0.0, E.MAX_EXPECTED_HET)
HET_OR_MISSING = HET | st.just(float("nan"))
NON_FINITE = st.sampled_from([float("inf"), float("-inf")])

het_maps = st.dictionaries(st.sampled_from(LABELS), HET, min_size=1, max_size=6)
# At least one sample, so the cohort is one a score can be computed for.
cohorts = st.dictionaries(
    st.sampled_from(LABELS), st.integers(0, 500), min_size=1, max_size=6
).filter(lambda d: sum(d.values()) > 0)


# ---------------------------------------------------------------------------
# Ranges and scales
# ---------------------------------------------------------------------------

@given(het=het_maps)
def test_het_balance_is_a_fraction(het):
    """The balance is documented as a 0-1 ratio."""
    hb = E.compute_heterozygosity_balance(het)
    assert hb is not None and 0.0 <= hb <= 1.0


@given(n=st.integers(0, 40), k=st.integers(0, 2000))
def test_fst_coverage_is_a_fraction_or_none(n, k):
    fc = E.compute_fst_coverage(n, k)
    assert fc is None or 0.0 <= fc <= 1.0


@given(pops=st.sets(st.sampled_from(LABELS), max_size=11))
def test_geographic_spread_is_a_fraction(pops):
    assert 0.0 <= E.compute_geographic_spread(pops) <= 1.0


@given(counts=cohorts)
def test_representation_index_is_a_fraction_or_none(counts):
    ri = E.compute_representation_index(counts)["representation_index"]
    assert ri is None or 0.0 <= ri <= 1.0


@given(counts=cohorts, het=het_maps, k=st.integers(0, 50))
@settings(deadline=None)
def test_score_stays_on_its_documented_scale(counts, het, k):
    """SKILL.md: "a composite 0-100 score"."""
    r = E.compute_heim_score(counts, het, k)
    assert 0.0 <= r["heim_score"] <= 100.0
    assert r["rating"] in {"Excellent", "Good", "Fair", "Poor", "Critical"}


# ---------------------------------------------------------------------------
# Nothing confident out of nothing
# ---------------------------------------------------------------------------

@given(het=st.dictionaries(st.sampled_from(LABELS), st.just(float("nan")),
                           min_size=1, max_size=6))
def test_nothing_measured_is_not_confident(het):
    """The defect AGENTS.md records: every population NaN must not score 1.0.

    It must not score 0.0 either: zero is the worst possible diversity, which
    a cohort nothing is known about has not earned. The function says None.
    """
    assert E.compute_heterozygosity_balance(het) is None


def test_empty_het_is_not_confident():
    assert E.compute_heterozygosity_balance({}) is None


@given(v=NON_FINITE)
def test_infinite_het_is_refused(v):
    """Finding 4. `np.isnan` was filtered and `np.isinf` was not, so an
    infinity, and a mean of `+inf` and `-inf`, came back through
    `min(1.0, ...)` as a perfect 1.0."""
    with pytest.raises(ValueError, match="not a finite number"):
        E.compute_heterozygosity_balance({"AFR": v})
    with pytest.raises(ValueError, match="not a finite number"):
        E.compute_heterozygosity_balance({"AFR": float("inf"), "EUR": float("-inf")})


@given(v=st.floats(-1e6, -1e-9))
def test_negative_het_is_refused(v):
    with pytest.raises(ValueError, match="negative"):
        E.compute_heterozygosity_balance({"AFR": v})


@given(v=st.floats(E.MAX_EXPECTED_HET + 1e-6, 1.0))
@example(v=1.0)
def test_observed_het_passed_by_mistake_is_refused(v):
    """The unit mismatch. The 0.5 divisor is the maximum of expected
    heterozygosity (2pq); observed heterozygosity runs to 1.0, so passing it
    saturated the component at half the diversity it claims to measure."""
    with pytest.raises(ValueError, match="above the theoretical maximum"):
        E.compute_heterozygosity_balance({"AFR": v})


@given(counts=st.dictionaries(st.sampled_from(LABELS), st.just(0),
                              min_size=1, max_size=4))
def test_a_cohort_with_no_samples_is_not_scored(counts):
    """Finding 6. A population listed with a count of zero is not present, so
    a cohort of nothing but those has no samples and earns no score."""
    with pytest.raises(ValueError, match="at least one sample"):
        E.compute_heim_score(counts, {"AFR": 0.3}, 0)


@given(n=st.integers(1, 20), zero=st.sampled_from(POPS))
def test_a_population_with_no_calls_is_reported(n, zero):
    """Finding 5. The NaN filter dropped a population with no valid calls and
    the result said nothing about it. It is now listed, and the FST
    denominator counts only the populations that were measured."""
    het = {"AFR": float("nan"), "EUR": 0.3}
    r = E.compute_heim_score({"AFR": n, "EUR": n}, het, 0)
    assert r["unmeasured_populations"] == ["AFR"]
    assert "AFR" in r["indeterminate_components"]["unmeasured_populations"]
    assert r["n_populations"] == 2
    assert r["n_populations_measured"] == 1
    # One measured population leaves no pair, so coverage is not determined.
    assert r["components"]["fst_coverage"] is None
    assert "fst_coverage" in r["indeterminate_components"]


# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

@given(n=st.integers(1, 100))
@example(n=10)
def test_unknown_ancestry_is_flagged_whatever_its_case(n):
    """Finding 1. The guard read `pop_counts.get("UNKNOWN", 0)`, so it fired
    for one spelling only; neither `parse_ancestry_csv` nor
    `load_population_map` normalised a user-supplied label."""
    for spelling in ("UNKNOWN", "Unknown", "unknown", " unknown "):
        r = E.compute_representation_index({spelling: n})
        assert r["representation_index"] is None, spelling
        assert r["warning"] is not None, spelling


@given(a=st.integers(1, 100), b=st.integers(1, 100))
@example(a=1, b=1)
@settings(deadline=None)
def test_label_case_does_not_change_the_score(a, b):
    """Finding 2. `compute_geographic_spread` upper-cased a label and
    `compute_representation_index` did not, so a cohort written afr/eur scored
    47.1/100 where AFR/EUR scored 44.3/100."""
    upper = E.compute_heim_score({"AFR": a, "EUR": b}, {"AFR": 0.31, "EUR": 0.31}, 1)
    lower = E.compute_heim_score({"afr": a, "eur": b}, {"afr": 0.31, "eur": 0.31}, 1)
    assert upper["heim_score"] == lower["heim_score"]
    assert upper["components"] == lower["components"]


@given(a=st.integers(1, 100), b=st.integers(1, 100))
def test_labels_that_differ_only_in_case_are_one_population(a, b):
    r = E.compute_heim_score({"AFR": a, "afr": b}, {"AFR": 0.31}, 0)
    assert r["population_counts"] == {"AFR": a + b}
    assert r["n_populations"] == 1


@given(n=st.integers(1, 1000),
       label=st.sampled_from(["ZZZ", "British", "Han", "unknown", "Other"]))
@example(n=10, label="ZZZ")
def test_no_reference_ancestry_means_no_representation_index(n, label):
    """Finding 3. The deviation was taken over the keys of GLOBAL_PROPORTIONS
    only, so samples the reference does not know never entered it and a cohort
    with no reference ancestry floored at 1 - 0.26 = 0.74, above the 0.17 a
    genuine all-African cohort earns."""
    r = E.compute_representation_index({label: n})
    assert r["representation_index"] is None
    assert r["warning"] is not None
    assert r["unknown_labels"] == [E.normalise_population_label(label)]


@given(counts=cohorts, drop=st.sampled_from(POPS))
@settings(deadline=None)
def test_losing_a_label_never_raises_the_representation_index(counts, drop):
    """More evidence in one direction never moves the result the other way:
    relabelling known samples as unknown is strictly less information about
    representation, so it must not raise the index."""
    before = E.compute_representation_index(counts)["representation_index"]
    assume(before is not None)
    moved = dict(counts)
    n = moved.pop(drop, 0)
    assume(n > 0)
    moved["UNKNOWN"] = moved.get("UNKNOWN", 0) + n
    after = E.compute_representation_index(moved)["representation_index"]
    assert after is None or after <= before + 1e-12


# ---------------------------------------------------------------------------
# Order, monotonicity and weights
# ---------------------------------------------------------------------------

@given(counts=cohorts, het=het_maps, k=st.integers(0, 50))
@settings(deadline=None)
def test_score_does_not_depend_on_key_order(counts, het, k):
    """`pop_counts` comes from a Counter over the VCF's sample order."""
    a = E.compute_heim_score(counts, het, k)
    b = E.compute_heim_score(
        dict(reversed(list(counts.items()))), dict(reversed(list(het.items()))), k
    )
    assert a["heim_score"] == b["heim_score"]
    assert a["rating"] == b["rating"]


@given(counts=cohorts, base=HET, bump=HET, k=st.integers(0, 50))
@settings(deadline=None)
def test_more_heterozygosity_never_lowers_the_score(counts, base, bump, k):
    lo = {p: base for p in counts}
    hi = {p: min(E.MAX_EXPECTED_HET, base + bump) for p in counts}
    assert (
        E.compute_heim_score(counts, hi, k)["heim_score"]
        >= E.compute_heim_score(counts, lo, k)["heim_score"]
    )


@given(counts=cohorts, het=het_maps, k=st.integers(0, 20), more=st.integers(0, 20))
@settings(deadline=None)
def test_more_fst_pairs_never_lowers_the_score(counts, het, k, more):
    assert (
        E.compute_heim_score(counts, het, k + more)["heim_score"]
        >= E.compute_heim_score(counts, het, k)["heim_score"]
    )


@given(w=st.tuples(*[st.floats(0.0, 10.0)] * 4), counts=cohorts, het=het_maps)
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


@given(w=st.floats(1e308, 1.7e308).filter(math.isfinite))
@example(w=1e308)
def test_weights_that_overflow_their_sum_are_rejected(w):
    """Four finite weights can still sum to infinity; every normalised weight
    would then be 0.0 and the score a silent 0."""
    with pytest.raises(ValueError, match="sum to infinity"):
        E.compute_heim_score({"AFR": 10}, {"AFR": 0.3}, 0, (w, w, w, w))


@given(counts=cohorts, het=het_maps)
@settings(deadline=None)
def test_negative_sample_counts_are_rejected(counts, het):
    bad = dict(counts)
    bad["AFR"] = -1
    with pytest.raises(ValueError, match="negative sample count"):
        E.compute_heim_score(bad, het, 0)


# ---------------------------------------------------------------------------
# Known answers, from outside the repo
# ---------------------------------------------------------------------------

def test_het_balance_known_answers():
    """Expected heterozygosity is 2pq (Nei 1973, gene diversity). Its maximum
    over a biallelic site is 0.5, at p = q = 0.5, which is the denominator the
    component divides by. The two values below are computed from 2pq by hand,
    not from the code under test.
    """
    # p = 0.5: 2 * 0.5 * 0.5 = 0.5, the maximum, so the balance is 1.
    assert E.compute_heterozygosity_balance({"AFR": 2 * 0.5 * 0.5}) == 1.0
    # p = 0.1: 2 * 0.1 * 0.9 = 0.18, which is 0.36 of the maximum.
    assert math.isclose(
        E.compute_heterozygosity_balance({"AFR": 2 * 0.1 * 0.9}), 0.36, abs_tol=1e-12
    )


def test_representation_index_known_answer():
    """For a cohort whose ancestry is entirely in the reference, the index is
    the documented `1 - max_deviation_from_global_proportions`. An all-African
    cohort deviates by 1 - 0.17 = 0.83 on AFR, which is the largest deviation,
    so the index is 0.17.
    """
    r = E.compute_representation_index({"AFR": 100})
    assert math.isclose(r["representation_index"], 0.17, abs_tol=1e-9)
