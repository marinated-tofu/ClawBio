import ClawBio.Equity.Rules

/-!
# equity-scorer: more evidence never moves the result the other way

AGENTS.md asks for this property on scores and indices, and on labels it is
the one the representation index used to break: adding samples whose ancestry
is unknown diluted an over-represented population and *raised* the index.

These are the rules that compare two scorings at once, which a sampling
property test can only sample. They are in their own module because
`decide` holds every proof term it builds in memory, and one module with all
of equity-scorer's rules in it runs the kernel out of memory on a 15 GB
machine.
-/

namespace ClawBio.Equity

set_option maxRecDepth 1000000
set_option maxHeartbeats 4000000

/-- **3. More heterozygosity never lowers the score.** The direction-of-
evidence property: heterozygosity balance is a diversity signal, so a cohort
measured as more heterozygous must not score as less equitable. -/
theorem moreHeterozygosityNeverLowers :
    allInputs.all (fun i =>
      let ns := normalised i.cohort
      hetValuesSpace.all fun h =>
        h < i.het
          || (scoreIn ns i.pattern h i.fstComputed i.weights).getD 0
               ≥ (scoreIn ns i.pattern i.het i.fstComputed i.weights).getD 0) = true := by
  decide

/-- **14. Relabelling known samples as unknown never raises the representation
index.** The direction-of-evidence property for labels: unknown ancestry is
strictly less information about representation, so it cannot improve the
index. This is what the scaling by the known fraction buys; with the old
`1 - max_deviation` over the whole cohort, adding unknown samples diluted an
over-represented population and raised the index. -/
theorem losingALabelNeverRaisesTheIndex :
    cohorts.all (fun c =>
      globalPops.all fun p =>
        let moved := c.map fun x =>
          (if normalisePop x.1 == p then Pop.unknownUpper else x.1, x.2)
        (representationIndex moved).getD 0 ≤ (representationIndex c).getD 0) = true := by
  decide


end ClawBio.Equity
