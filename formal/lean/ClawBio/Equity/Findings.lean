import ClawBio.Equity.Score

/-!
# Rules equity-scorer does not keep

Each rule here was written down beside the ones in `Rules.lean`, before any of
them was checked. These are the ones that turned out to be false. They are
recorded, not patched: what the HEIM metric ought to say about a cohort whose
ancestry the tables do not recognise is a health-equity decision, not a
refactor.

Every finding is also reproduced against the real Python, as a strict
`xfail` in `skills/equity-scorer/tests/test_equity_properties.py`; the
numbers quoted below were read off live runs, not off this model. Finding 4
has no statement here at all, because it needs infinity, which `Int` has not
got.

AGENTS.md records a past defect of this skill as the example of its first
property: "`min(1.0, nan)` is `1.0`, so a population with no calls scored as
perfect heterozygosity balance". `Rules.lean`'s rule 8 shows the filter that
fixed it does hold for a cohort with no calls anywhere. Findings 4 and 5 are
the two corners it left: the filter tests `np.isnan` and not `np.isinf`, and
it drops a no-call population rather than lowering confidence in the result.
-/

namespace ClawBio.Equity

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- The default weights, for the witnesses. -/
def defaultW : Weights := ⟨35, 25, 20, 20⟩

def at' (c : Cohort) (p : HetPattern) (h : Int) (f : Nat) : Input :=
  { cohort := c, pattern := p, het := h, fstComputed := f, weights := defaultW }

/-! ## Finding 1. Unknown ancestry is only recognised in upper case

**The rule.** A cohort whose ancestry is entirely unknown is never given a
representation index.

`compute_representation_index` has exactly this guard, and it is the right
one: above half UNKNOWN it returns `None` with a warning saying the index is
unreliable. But it reads `pop_counts.get("UNKNOWN", 0)`, so it recognises one
spelling. `parse_ancestry_csv` passes the population column through as the
user wrote it and `load_population_map` passes a `--pop-map`'s column through
as the user wrote it, so `"unknown"` reaches `pop_counts` unchanged. -/
theorem unknownAncestryIsAlwaysFlagged_isFalse :
    cohorts.all (fun c =>
      !(c.all fun x => x.1 == Pop.unknownUpper || x.1 == Pop.unknownLower)
        || representationIndex c == none) = false := by
  decide

/-- The counterexample. A cohort of ten samples of unknown ancestry, spelled
`"unknown"`, is given a representation index of 0.74 out of 1 -- while the
same cohort spelled `"UNKNOWN"` is correctly given none at all. Live, through
`run_csv_pipeline`: 38.4/100 "Poor" against 12.5/100 "Critical". -/
theorem unknownLowerIsScored :
    representationIndex [(Pop.unknownLower, 10)] == some 7400
      && representationIndex [(Pop.unknownUpper, 10)] == none := by
  decide

/-! ## Finding 2. The letter case of a label changes the score

**The rule.** Writing a population's label in a different case never changes
the score.

`compute_geographic_spread` upper-cases a label before looking it up;
`compute_representation_index` does not. So the two components of one score
disagree about whether `"afr"` is African: the spread credits Africa, and the
index treats the cohort as having no African samples at all -- which, because
of finding 3, scores *higher*. -/
theorem labelCaseNeverChangesTheScore_isFalse :
    hetValuesSpace.all (fun h =>
      fstCounts.all fun f =>
        heimScore (at' [(Pop.afr, 10)] HetPattern.uniform h f)
          == heimScore (at' [(Pop.afrLower, 10)] HetPattern.uniform h f)) = false := by
  decide

/-- The counterexample. Ten African samples at a mean heterozygosity of 0.25
score 21.30/100, "Poor". The same ten samples with the label written `"afr"`
score 41.25/100, "Fair" -- a different rating for the same cohort, decided by
the shift key. -/
theorem labelCaseWitness :
    heimScore (at' [(Pop.afr, 10)] HetPattern.uniform 2500 0) == 2130
      && heimScore (at' [(Pop.afrLower, 10)] HetPattern.uniform 2500 0) == 4125 := by
  decide

/-! ## Finding 3. Unrecognised ancestry outscores real single-ancestry cohorts

**The rule.** A cohort in which no sample belongs to any of the seven global
populations never scores better on representation than a cohort that belongs
entirely to one of them.

`max_deviation` is a maximum over the keys of `GLOBAL_PROPORTIONS` of
`|sample_share - global_share|`, and `sample_props.get(pop, 0.0)` is only ever
asked about those keys. Samples from a population the table does not know
therefore never enter the deviation: they only dilute everyone else's share.
With nothing recognised at all, every share is 0 and the deviation is just the
largest global proportion, so the index floors at
`1 - max(GLOBAL_PROPORTIONS.values()) = 1 - 0.26 = 0.74`. A genuine all-African
cohort earns 0.17. The metric reads a cohort of unclassified ancestry as four
times better represented than a real African cohort, which is the opposite of
what a health-equity index is for. -/
theorem unrecognisedAncestryNeverOutscores_isFalse :
    cohorts.all (fun c =>
      !(c.all fun x => globalProportion x.1 == 0)
        || (representationIndex c).getD 0 ≤ (representationIndex [(Pop.afr, 10)]).getD 0)
      = false := by
  decide

/-- The counterexample, with the floor and the all-African index side by
side. -/
theorem unrecognisedAncestryWitness :
    representationIndex [(Pop.other, 10)] == some 7400
      && representationIndex [(Pop.afr, 10)] == some 1700 := by
  decide

/-! ## Finding 4. Not stated here

`compute_heterozygosity_balance` filters `np.isnan` but not `np.isinf`, so
`{"AFR": inf}` still reaches `min(1.0, inf/0.5)` and scores a perfect 1.0, and
`{"AFR": inf, "EUR": -inf}` has a mean of NaN that `min(1.0, nan)` turns back
into 1.0 -- the swallow AGENTS.md records as fixed, reachable again by a route
the fix did not cover. A negative value escapes the documented range
downwards: `{"AFR": -1.0}` is -2.0.

`Int` has no infinity and no NaN, so none of that can be stated in this model
at all. It is a strict `xfail` in
`skills/equity-scorer/tests/test_equity_properties.py` instead
(`test_infinite_het_is_not_confident`). This is the one place where the
Hypothesis half of the work reaches something the Lean half cannot. -/

/-! ## Finding 5. A population with no calls is dropped, not flagged

**The rule.** If any population in the cohort has no valid genotype calls, the
heterozygosity balance is not perfect.

The `np.isnan` filter drops that population and averages the rest, so the
score is computed as though the population had never been sampled, with no
warning anywhere in the result dict. Combined with the `min(1.0, mean/0.5)`
saturation -- any mean at or above 0.5 reports 1.0 -- one fully called
population beside one that failed entirely still reports a perfect
heterozygosity balance. Live: `compute_heterozygosity_balance({"AFR": nan,
"EUR": 0.6})` is 1.0. -/
theorem noCallPopulationIsNeverPerfect_isFalse :
    allInputs.all (fun i =>
      i.pattern != HetPattern.firstNoCall
        || i.cohort.length < 2
        || (components i).heterozygosity < unit) = false := by
  decide

/-- The counterexample: two populations, the first with no calls at all, the
second measured at exactly the theoretical maximum. -/
theorem noCallPopulationWitness :
    hetBalance (hetValues (at' [(Pop.afr, 10), (Pop.eur, 10)] HetPattern.firstNoCall 5000 0))
      == unit := by
  decide

/-! ## Finding 6. A cohort with no samples still earns a score

**The rule.** A cohort with no samples is never rated above Critical.

`compute_representation_index` does return `None` with "No samples provided."
on a zero total, and `compute_heim_score` scores that as 0 -- so far so good.
But geographic spread is handed `set(pop_counts.keys())` and counts a label
whatever its sample count, `n_populations` is `len(pop_counts)` for the same
reason, and the heterozygosity balance takes the caller's number at face
value. A cohort of one population with zero samples and a heterozygosity of
1.0 scores 27.85/100, "Poor".

This one is reachable only through the importable API: both pipelines build
`pop_counts` with a `Counter`, which never produces a zero. Severity is
therefore low, and it is recorded here rather than as a pipeline defect. -/
theorem emptyCohortIsNeverRatedAboveCritical_isFalse :
    allInputs.all (fun i =>
      cohortTotal i.cohort > 0 || rating i == Rating.critical) = false := by
  decide

theorem emptyCohortWitness :
    heimScore (at' [(Pop.afr, 0)] HetPattern.uniform 10000 0) == 2785
      && rating (at' [(Pop.afr, 0)] HetPattern.uniform 10000 0) == Rating.poor := by
  decide

end ClawBio.Equity
