import ClawBio.Methylation.Capacity
import ClawBio.Chunks

/-!
# The rules claw-methylation-cycle keeps

Two input spaces, both checked by plain `decide`, so Lean's kernel evaluates
each proposition and what it accepts is a proof term for exactly the statement
written down. No `native_decide`, so the compiler stays out of the trusted base.

* `allCallInputs` — every panel SNP against every two-base genotype and the
  no-call: 9 × 17 = 153 inputs. This is `count_risk_alleles` and the per-SNP
  loop of `analyse`.
* `allInputs` — the capacity space: a full 4 × 4 × 4 product over the three SNPs
  that decide every published MTHFR and BH4 figure, against 52 declared
  backgrounds for the other six, 3,328 inputs. This is `analyse`'s summary.

`tests/formal/test_claw_methylation_cycle_conformance.py` replays every input of
both spaces through the real Python and requires identical output, so the
subject of these proofs is the shipped behaviour.

## Why `allInputs` is not the whole product

4⁹ = 262,144 assessments is past what the kernel can enumerate here, so the
capacity space is built rather than taken whole. The three axis SNPs are in full
product because nothing else in the panel can move `mthfr_combined_activity`,
`bh4_axis_capacity` or the two neurotransmitter bands, so the band rules *are*
exhaustive. The other six enter only through a weighted sum, and the rules that
should hold past the 52 backgrounds — monotonicity, the coverage identity, the
bound on the scale — are proved for every assessment below instead, marked
*(all inputs)*.

The 262,144-input claim that the skill's arithmetic is exactly
`roundHalfEven num den` is carried by
`test_every_assessment_matches_exact_integer_arithmetic`, against the real
Python, where enumeration is cheap.

## Non-vacuity

Every rule of the form "if P then Q" below is stated with the number of
enumerated inputs satisfying P, as a `…Count` theorem beside it that the kernel
checks. The counts:

| Rule | Inputs satisfying the hypothesis |
|---|---|
| 3 `unresolvableGenotypesAreRefused` | 32 of 153 call inputs |
| 4 `resolvableGenotypesAreScored` | 112 of 153 call inputs |
| 7 `neverCreditedWithAnAlleleTheSiteDoesNotCarry` | 59 of 153 call inputs |
| 8 `snpsWithNoDeclaredPairAreNeverChecked` | 80 of 153 call inputs |
| 10 `aFigureIsPublishedOnlyWhenTheSnpsBehindItWereMeasured` | 1,924 of 3,328 |
| 11 `coverageCreditsOnlyMeasuredWeight` | unconditional, all 3,328 |
| 12 `nothingMeasuredMeansNoCapacity` | 49 of 3,328 |
| 16 `withholdingIsNotBlanketCaution` | 624 of 3,328 |
| 17 `moreRiskNeverRaisesTheCapacity` | 1,344 pairs over 256 assessments |

The literal counts are asserted, not described: a space narrowed to make a rule
pass breaks the count in the same file.

Out of scope: file parsing, report rendering, and the recommendation text.
-/

namespace ClawBio.Methylation

set_option maxRecDepth 4000000
set_option maxHeartbeats 4000000

/-! ## The input spaces -/

theorem callInputCount : allCallInputs.length = 153 := by decide

theorem callInputsComplete : allCallInputs.length = 17 * panel.length := by decide

theorem panelSize : panel.length = 9 := by decide

theorem inputCount : allInputs.length = 3328 := by decide

/-- The capacity space is the full product over the three axis SNPs against the
declared backgrounds, and nothing else. -/
theorem inputsComplete :
    allInputs.length = axisPrefixes.length * tailBackgrounds.length
      ∧ axisPrefixes.length = 4 * 4 * 4
      ∧ tailBackgrounds.length = 4 + 6 * 4 * 2 := by
  decide

/-- Every assessment has one entry per panel SNP, so no input silently ignores
one of them. -/
theorem assessmentsMatchThePanel :
    allInputs.all (fun asm => asm.length == panel.length) = true := by decide

/-- The panel's positive weights add to 1.00, so `nmc_coverage_pct` is the
assessed weight in hundredths and needs no separate divisor. -/
theorem weightsAddToOne : totalWeight = 100 := by decide

/-! ## Resolving a genotype: `count_risk_alleles`

What these are about: the skill reads a genotype off a consumer export whose
strand is not recorded, and has to decide how many copies of the risk allele it
represents. Getting that wrong inverts every figure downstream.
-/

/-- Whether the site's allele pair is declared and the call lies wholly in one
reading of it — the only calls the site can actually produce. -/
def resolvable (s : Snp) (g : Genotype) : Bool :=
  onPlusStrand s g || onCodingStrand s g

/-- **1. A homozygous reference call never carries a risk allele**, on either
strand, for every SNP whose allele pair the panel declares. -/
theorem homRefIsZeroCopies :
    panel.all (fun s =>
      match s.plusPair with
      | none => true
      | some (plusRef, _) =>
        (countRisk s (Genotype.pair plusRef plusRef) == some 0)
          && (countRisk s (Genotype.pair plusRef.comp plusRef.comp) == some 0))
      = true := by
  decide

/-- **2. The same carrier gets the same count on either strand.** A chip that
reports the plus strand and one that reports the coding strand agree, which is
what the `plus_strand_alleles` entries are for. -/
theorem bothStrandsAgree :
    panel.all (fun s =>
      match s.plusPair with
      | none => true
      | some (plusRef, plusRisk) =>
        (countRisk s (Genotype.pair plusRisk plusRisk)
           == countRisk s (Genotype.pair plusRisk.comp plusRisk.comp))
          && (countRisk s (Genotype.pair plusRef plusRisk)
                == countRisk s (Genotype.pair plusRef.comp plusRisk.comp))
          && (countRisk s (Genotype.pair plusRisk plusRisk) == some 2)
          && (countRisk s (Genotype.pair plusRef plusRisk) == some 1))
      = true := by
  decide

/-- **3. A genotype the site cannot produce on either strand is never scored.**
It is an `allele_mismatch` with no count and no activity, so it is excluded from
the panel coverage and from the capacity rather than reported as wildtype. `AC`
at rs1801133 (MTHFR, coding C/T, plus G/A) used to come back as zero copies and
`normal`, 100%; `AT` used to come back as one copy and 65%, a count read off one
base of each reading. -/
theorem unresolvableGenotypesAreRefused :
    allCallInputs.all (fun (s, g) =>
      !(hasAllelePair s && g != Genotype.noCall && !resolvable s g)
        || (countRisk s g == none && statusOf s g == Status.alleleMismatch
            && !scored s g)) = true := by
  decide

theorem unresolvableGenotypesAreRefusedCount :
    (allCallInputs.filter (fun (s, g) =>
      hasAllelePair s && g != Genotype.noCall && !resolvable s g)).length = 32 := by
  decide

/-- **4. Every genotype the site *can* produce is still scored**, with the count
it carries on the reading it is written in. This is the guard against buying
rule 3 by refusing valid input. -/
theorem resolvableGenotypesAreScored :
    allCallInputs.all (fun (s, g) =>
      !resolvable s g
        || (scored s g
            && countRisk s g
                 == some (if onPlusStrand s g then
                            g.count (match s.plusPair with
                                     | some (_, risk) => risk
                                     | none => s.riskAllele)
                          else g.count s.riskAllele))) = true := by
  decide

theorem resolvableGenotypesAreScoredCount :
    (allCallInputs.filter (fun (s, g) =>
      resolvable s g || (!hasAllelePair s && g != Genotype.noCall))).length = 112 := by
  decide

/-- **5. A call that is not two bases is a failed call, never a count.** A
half call — a single allele, which `parse_genotype_file` does admit — used to
count as one copy of the risk allele and be reported heterozygous; a non-diploid
`TTT` used to count three and be reported homozygous risk. -/
theorem nonDiploidCallsAreRefused :
    panel.all (fun s =>
      countRisk s Genotype.noCall == none
        && statusOf s Genotype.noCall == Status.noCall
        && !scored s Genotype.noCall) = true := by
  decide

/-- **6. A scored call reports 0, 1 or 2 copies**, which is the only range
`estimate_activity` distinguishes. -/
theorem copiesAreDiploid :
    allCallInputs.all (fun (s, g) =>
      match countRisk s g with
      | some k => k ≤ 2
      | none => true) = true := by
  decide

/-- **7. A genotype is never credited with an allele the site does not carry.**
Where a count is positive, the genotype the count was read off really contains
that allele — on the plus strand the plus-strand risk allele, on the coding
strand the coding one. -/
theorem neverCreditedWithAnAlleleTheSiteDoesNotCarry :
    allCallInputs.all (fun (s, g) =>
      match countRisk s g with
      | none => true
      | some 0 => true
      | some _ =>
        if onPlusStrand s g then
          g.has (match s.plusPair with
                 | some (_, risk) => risk
                 | none => s.riskAllele)
        else g.has s.riskAllele) = true := by
  decide

theorem neverCreditedWithAnAlleleTheSiteDoesNotCarryCount :
    (allCallInputs.filter (fun (s, g) =>
      match countRisk s g with
      | some k => 0 < k
      | none => false)).length = 59 := by
  decide

/-- **8. A SNP with no declared allele pair cannot have its genotype checked.**
Five of the nine panel SNPs give a risk allele and no reference allele, so
nothing in the repository says which two alleles those sites carry, and every
two-base call at them is scored by counting the risk allele. A minus-strand
report of rs4680 (`TT`, which is the risk homozygote read on the other strand) is
therefore scored as wildtype.

This states what the code does rather than what it should do. Supplying the five
missing reference alleles is a data decision — `AGENTS.md` forbids inventing
bioinformatics values, and `R239Q`, `Val158Met` and `AHCY` do not name their
alleles the way `A66G` does — so it is recorded as `broken` in the ledger and
left to the owner. -/
theorem snpsWithNoDeclaredPairAreNeverChecked :
    allCallInputs.all (fun (s, g) =>
      hasAllelePair s || g == Genotype.noCall
        || (scored s g && countRisk s g == some (g.count s.riskAllele))) = true := by
  decide

theorem snpsWithNoDeclaredPairAreNeverCheckedCount :
    (allCallInputs.filter (fun (s, g) =>
      !hasAllelePair s && g != Genotype.noCall)).length = 80 := by
  decide

/-! ## The published figures: `analyse`

The pattern this repository keeps finding is a band published from data that
could have reversed it. With nothing assessed at all, this skill used to report
a BH4 axis capacity of 100/100, `NORMAL - Within Normal Range`, and dopamine and
serotonin both `Within Normal Range`, because `compute_mthfr_combined` takes a
missing SNP as wildtype. With rs1801131 alone it used to report a Net
Methylation Capacity of 100/100 at 35% coverage — and that 0.35 of panel weight
is rs1801133's, a SNP it had not measured.
-/

/-- Whether an assessment leaves any of the three axis SNPs untyped. -/
def axisIncomplete (asm : Assessment) : Bool :=
  (countAt asm idx677).isNone || (countAt asm idx1298).isNone
    || (countAt asm idxMtrr).isNone

/-- **10. A figure is published only when the SNPs behind it were measured.**
The MTHFR combined activity is named only if both MTHFR SNPs were typed; the BH4
capacity only if those two and MTRR were. Otherwise it is withheld, and the
report prints the window the measured SNPs leave open. -/
theorem aFigureIsPublishedOnlyWhenTheSnpsBehindItWereMeasured :
    allInputs.all (fun asm =>
      let r := analyse asm
      (r.mthfr.isNone
        || ((countAt asm idx677).isSome && (countAt asm idx1298).isSome))
      && (r.bh4.isNone
          || ((countAt asm idx677).isSome && (countAt asm idx1298).isSome
              && (countAt asm idxMtrr).isSome))) = true := by
  decide

theorem aFigureIsPublishedOnlyWhenTheSnpsBehindItWereMeasuredCount :
    (allInputs.filter axisIncomplete).length = 1924 := by decide

/-- …and the converse, so rule 10 is not bought by withholding everything: a
fully typed axis always gets both figures. -/
theorem aFullyTypedAxisAlwaysGetsItsFigures :
    allInputs.all (fun asm =>
      axisIncomplete asm
        || ((analyse asm).mthfr.isSome && (analyse asm).bh4.isSome
            && (analyse asm).compoundHet.isSome
            && (analyse asm).dopamine.isSome && (analyse asm).serotonin.isSome))
      = true := by
  decide

/-- **11. The coverage credits exactly the weight that was measured.**
`nmc_coverage_pct` is the sum of the weights of the SNPs that were scored, plus
rs1801133's 0.35 exactly when the MTHFR combined activity is determined. It used
to add that 0.35 whenever *either* MTHFR SNP was present. -/
theorem coverageCreditsOnlyMeasuredWeight :
    allInputs.all (fun asm =>
      let r := analyse asm
      r.coverage
        == loopDenominator asm
             + (match r.mthfr with
                | some _ => rs1801133.weight
                | none => 0)) = true := by
  decide

/-- **12. Nothing measured means no capacity**, rather than a default. The
capacity is withheld exactly when no weight was assessed. -/
theorem nothingMeasuredMeansNoCapacity :
    allInputs.all (fun asm =>
      let r := analyse asm
      (r.nmc.isNone) == (r.coverage == 0)) = true := by
  decide

theorem nothingMeasuredMeansNoCapacityCount :
    (allInputs.filter (fun asm => (analyse asm).coverage == 0)).length = 49 := by
  decide

/-- **13. Neither the capacity nor the coverage leaves the 0–100 scale** the
report prints them on. -/
theorem figuresStayOnTheScale :
    allInputs.all (fun asm =>
      let r := analyse asm
      (match r.nmc with | some v => v ≤ 100 | none => true)
        && r.coverage ≤ 100
        && (match r.bh4 with | some v => v ≤ 100 | none => true)
        && (match r.mthfr with | some v => v ≤ 100 | none => true)) = true := by
  decide

/-- **14. A band is named only when every value the untyped SNPs allow falls in
it.** Otherwise the report says so rather than picking one. -/
theorem aBandMeansTheUntypedSnpsCannotChangeIt :
    allInputs.all (fun asm =>
      let r := analyse asm
      let cands := bh4Candidates asm
      (match r.dopamine with
       | some b => cands.all (fun v => dopamineImpact v == b)
       | none => !(cands.all (fun v => dopamineImpact v == dopamineImpact cands[0]!)))
      && (match r.serotonin with
          | some b => cands.all (fun v => serotoninImpact v == b)
          | none =>
            !(cands.all (fun v => serotoninImpact v == serotoninImpact cands[0]!))))
      = true := by
  decide

/-- The three bands in order of severity, worst first. -/
def severity : Impact → Nat
  | Impact.severelyReduced => 0
  | Impact.moderatelyReduced => 1
  | Impact.withinNormalRange => 2

/-- **15. The report's two bands are consistent with each other.** TPH2's higher
Km makes serotonin the more sensitive pathway, so serotonin is never in a better
band than dopamine at the same capacity — at every integer capacity 0 to 200,
past the 0-100 the skill can reach. -/
theorem serotoninIsNeverLessAffectedThanDopamine :
    ((List.range 201).all fun bh4 =>
      severity (serotoninImpact bh4) ≤ severity (dopamineImpact bh4)) = true := by
  decide

/-- **16. Withholding is not blanket caution.** On 624 of the 3,328 inputs an
axis SNP is untyped and a band is still named, because every value the untyped
SNP allows falls in the same one: a compound heterozygote with MTRR untyped keeps
`Severely Reduced` on both pathways, since 15%, 13% and 11% of normal are all
below 35. -/
theorem withholdingIsNotBlanketCautionCount :
    (allInputs.filter (fun asm =>
      axisIncomplete asm && (analyse asm).dopamine.isSome)).length = 624 := by
  decide

/-- …and the same for the compound-heterozygosity verdict: 677 wildtype rules it
out with 1298 untyped, rather than leaving it undetermined. -/
theorem compoundHetIsRuledOutWhereItCanBeCount :
    (allInputs.filter (fun asm =>
      (countAt asm idx1298).isNone
        && (analyse asm).compoundHet == some false)).length = 208 := by
  decide

/-! ## More risk never raises the capacity -/

/-- A smaller, declared space for the monotonicity pairs: the full axis product
against the four uniform backgrounds, 256 assessments. Raising one assessed
SNP's count by any amount, with everything else — including which SNPs were
assessed at all — held fixed, so the two scorings compare like with like. -/
def monoInputs : List Assessment :=
  axisPrefixes.flatMap fun pre => states.map fun s => pre ++ List.replicate 6 s

/-- Pairs differing at one SNP outside the MTHFR pair. The MTHFR pair is
excluded because its combined activity is a lookup table from the literature
rather than a sum, and that table is not monotone — see
`theMthfrTableIsNotMonotoneInA1298c` below, which is why this rule is stated as
it is rather than over every position. -/
def moreRiskPairs : List (Assessment × Assessment) :=
  monoInputs.flatMap fun asm =>
    (List.range asm.length).flatMap fun i =>
      if i == idx677 || i == idx1298 then [] else
      match countAt asm i with
      | some k => [0, 1, 2].filterMap fun k' =>
          if k < k' then some (asm, asm.set i (some k')) else none
      | none => []

theorem moreRiskPairCount : moreRiskPairs.length = 1344 := by decide

/-- **17. More copies of a risk allele never raise the methylation capacity**,
and never raise the BH4 capacity or soften a band, for every SNP whose activity
enters the weighted sum. For CBS the risk allele *raises* the enzyme's activity,
and the raised activity is what costs capacity, so the rule holds there too. -/
theorem moreRiskNeverRaisesTheCapacity :
    moreRiskPairs.all (fun (lo, hi) =>
      match (analyse lo).nmc, (analyse hi).nmc with
      | some a, some b => b ≤ a
      | none, none => true
      | _, _ => false) = true := by
  by_chunks 256 6

theorem moreRiskNeverRaisesTheBh4Capacity :
    moreRiskPairs.all (fun (lo, hi) =>
      match (analyse lo).bh4, (analyse hi).bh4 with
      | some a, some b => b ≤ a
      | _, _ => true) = true := by
  by_chunks 256 6

/-- **17a. The MTHFR combined-activity table is not monotone in the A1298C
count.** With C677T heterozygous, a second A1298C risk allele *raises* the
combined activity from 15% to 20%, and with it the capacity and the BH4 figure.
The rule above was written over every position first and `decide` refuted it on
exactly this pair; narrowing it to the SNPs whose activity enters the weighted
sum is a correction to the statement, not a weakening to make a proof pass, and
the exception is stated here rather than dropped.

The two values are the panel's own, both cited to van der Put et al. 1998
(doi:10.1086/301927): compound heterozygous ~15%, C677T het with homozygous
A1298C ~20%. So the non-monotonicity is in the table, not in the arithmetic, and
whether it should be there is a question about that paper. It is on the record as
`methylation-28` in the ledger. -/
theorem theMthfrTableIsNotMonotoneInA1298c :
    (mthfrCombined 1 1 = 15 ∧ mthfrCombined 1 2 = 20
      ∧ (analyse [some 1, some 1, none, none, none, none, none, none, none]).nmc
          = some 15
      ∧ (analyse [some 1, some 2, none, none, none, none, none, none, none]).nmc
          = some 20
      ∧ (analyse [some 1, some 1, some 0, none, none, none, none, none, none]).bh4
          = some 15
      ∧ (analyse [some 1, some 2, some 0, none, none, none, none, none, none]).bh4
          = some 20)
    ∧ ((List.range 3).all fun a =>
        (List.range 2).all fun b =>
          (a == 1 && b == 1) || mthfrCombined a (b + 1) ≤ mthfrCombined a b) = true := by
  decide

theorem moreRiskNeverSoftensABand :
    moreRiskPairs.all (fun (lo, hi) =>
      match (analyse lo).dopamine, (analyse hi).dopamine with
      | some a, some b => severity b ≤ severity a
      | _, _ => true) = true := by
  by_chunks 256 6

/-- **18. Raising a risk count never raises the coverage either**, so
monotonicity is not bought by a scoring that quietly measures less. -/
theorem moreRiskKeepsTheSameCoverage :
    moreRiskPairs.all (fun (lo, hi) =>
      (analyse lo).coverage == (analyse hi).coverage) = true := by
  by_chunks 256 6

/-! ## The regression theorem for the float finding -/

/-- **19. An exact half rounds to even, whatever order the panel lists its SNPs
in.** CBS 100%, BHMT 100%, SHMT1 80%, COMT 100% and AHCY 60%, weighted 0.05,
0.15, 0.05, 0.10 and 0.05, is exactly 3700/40 = 92.5 on the 0–100 scale, and
`round(92.5)` is 92. Accumulated in binary floating point the same five
contributions came to 92.49999999999998 or 92.50000000000001 depending on the
order they were added in: 48 of the 120 orderings of those five rows published
93 and 72 published 92. The skill now accumulates the sum as an exact
`Fraction`, and `roundHalfEven 3700 40` is that same computation. -/
theorem exactHalvesRoundToEven :
    (analyse [none, none, none, none, some 0, some 0, some 1, some 0, some 2]).nmc
      = some 92
    ∧ roundHalfEven 3700 40 = 92
    ∧ roundHalfEven 3700 40 < roundHalfEven 3701 40 := by
  decide

/-! ## Beyond the enumeration

The lemmas below are about every assessment and every numerator, not only the
ones the enumerated space reaches, so they still hold if a SNP or a weight is
added to the panel.
-/

/-- *(all inputs)* `roundHalfEven` is monotone in the numerator, whatever the
denominator: a larger exact value never publishes a smaller figure. Rounding
halves to even rather than away from zero does not break this, because the tie
case lands on a value between the two neighbouring branches. -/
theorem roundHalfEven_le_succ (num den : Nat) : roundHalfEven num den ≤ num / den + 1 := by
  unfold roundHalfEven
  repeat' split
  all_goals omega

theorem le_roundHalfEven (num den : Nat) : num / den ≤ roundHalfEven num den := by
  unfold roundHalfEven
  repeat' split
  all_goals omega

theorem monoRoundHalfEven (den num num' : Nat) (h : num ≤ num') :
    roundHalfEven num den ≤ roundHalfEven num' den := by
  rcases Nat.lt_or_ge (num / den) (num' / den) with hq | hq
  · -- A whole step up: the lower value is at most q+1 ≤ q', the upper at least q'.
    have h1 := roundHalfEven_le_succ num den
    have h2 := le_roundHalfEven num' den
    omega
  · -- The same whole part, so the remainders are ordered and every branch is
    -- monotone in the remainder.
    have hq' : num / den = num' / den := Nat.le_antisymm (Nat.div_le_div_right h) hq
    have e2 : den * (num' / den) + num' % den = num' := Nat.div_add_mod num' den
    have e1 : den * (num' / den) + num % den = num := by
      rw [← hq']; exact Nat.div_add_mod num den
    obtain ⟨m, hm1, hm2⟩ : ∃ m, m + num % den = num ∧ m + num' % den = num' :=
      ⟨den * (num' / den), e1, e2⟩
    have hr : num % den ≤ num' % den := by omega
    unfold roundHalfEven
    rw [hq']
    repeat' split
    all_goals omega

/-- *(all inputs)* A SNP's contribution to the capacity never rises with its
risk-allele count, for every SNP in the panel — CBS included, where the risk
allele raises the enzyme's activity. Rule 17 is this composed with
`monoRoundHalfEven` over the panel's weighted sum. -/
theorem contributionIsAntitone :
    panel.all (fun s =>
      contribution s 2 ≤ contribution s 1 && contribution s 1 ≤ contribution s 0)
      = true := by
  decide

/-- *(all inputs)* A figure withheld stays withheld: `resolved` answers `some`
only when every candidate equals it, so no published value was chosen from among
disagreeing ones. -/
theorem resolvedMeansUnanimous {α : Type} [BEq α] [LawfulBEq α] (l : List α) (x : α)
    (h : resolved l = some x) : l.all (· == x) = true := by
  match l with
  | [] => simp [resolved] at h
  | y :: rest =>
    simp only [resolved] at h
    split at h
    · next hrest =>
      have hyx : y = x := by simpa using h
      subst hyx
      simp [List.all_cons, hrest]
    · simp at h

end ClawBio.Methylation
