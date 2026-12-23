import ClawBio.Equity.Rules

/-!
# equity-scorer: input order, and more FST pairs

The other two rules that compare two scorings at once. They sit apart from
`Monotone.lean` for one reason only: `decide` holds every proof term it
builds, and four quantified rules in one module run the kernel out of memory
on a 15 GB machine. Nothing is weakened by the split; the input space is the
same `allInputs`.
-/

namespace ClawBio.Equity

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- **5. The score does not depend on the order the populations arrive in.**
`pop_counts` is built from a `Counter` over a sample list, so its key order
follows the order samples appear in the VCF. The heterozygosity is laid over
the cohort in order too, so the reversal moves it with the cohort; only the
`firstNoCall` pattern then picks a different population, which is the point:
*which* population has no calls must not matter either. -/
theorem orderIndependent :
    allInputs.all (fun i =>
      heimScore { i with cohort := i.cohort.reverse } == heimScore i) = true := by
  decide

/-- **4. Computing more pairwise FST values never lowers the score.** -/
theorem moreFstPairsNeverLowers :
    allInputs.all (fun i =>
      let ns := normalised i.cohort
      fstCounts.all fun f =>
        f < i.fstComputed
          || (scoreIn ns i.pattern i.het f i.weights).getD 0
               ≥ (scoreIn ns i.pattern i.het i.fstComputed i.weights).getD 0) = true := by
  decide

end ClawBio.Equity
