import ClawBio.Nutrigx.Score

/-!
# The rules nutrigx keeps

Two input spaces, both enumerated exhaustively and checked by `decide`, so
Lean's kernel evaluates each proposition and what it accepts is a proof term
for exactly the statement written down. No `native_decide`, so the compiler
stays out of the trusted base.

* `allCallInputs` — every panel SNP against every two-base genotype and the
  no-call: 28 × 17 = 476 inputs. This is `extract_snp_genotypes`.
* `allInputs` — every nutrient domain against every risk-count vector over its
  SNPs: 780 inputs. This is `compute_nutrient_risk_scores`.

`tests/formal/test_nutrigx_conformance.py` replays every input of both spaces
through the real Python and requires identical output, so the subject of these
proofs is the shipped behaviour. `inputsComplete` and `callInputsComplete` pin
the two spaces down, so narrowing what "every input" means would have to break
a theorem first.

Rules 16 to 20 are the five defects this model found, each now stated as a rule
that holds for the whole space rather than as a counterexample. `monoRounding`
and `monoRoundedCategory` hold for every weight and every numerator, past
anything an enumeration can reach.

Out of scope: file parsing, report rendering, and the figures.
-/

namespace ClawBio.Nutrigx

set_option maxRecDepth 1000000
set_option maxHeartbeats 1000000

/-! ## The input spaces -/

/-- Every panel SNP against every genotype the model covers: 16 two-base calls
plus the no-call, which stands for every field that is not two bases. -/
theorem callInputsComplete : allCallInputs.length = 17 * panel.length := by decide

theorem callInputCount : allCallInputs.length = 476 := by decide

/-- The scoring space is every domain with every risk-count vector of its own
length: four choices per SNP, so `4 ^ k` for a domain with k SNPs. -/
theorem inputsComplete :
    allInputs.length = (domains.map (fun d => 4 ^ d.snps.length)).sum := by
  decide

theorem inputCount : allInputs.length = 780 := by decide

/-- Every risk-count vector has one entry per SNP, so no domain is checked on
a vector that silently ignores one of its SNPs. -/
theorem callsMatchSnps :
    allInputs.all (fun (d, calls) => calls.length == d.snps.length) = true := by
  decide

/-- Every panel SNP is in exactly one domain, so the two spaces cover the same
panel. -/
theorem panelIsPartitionedByDomain :
    (panel.length == (domains.map (fun d => d.snps.length)).sum
      && panel.length == 28) = true := by
  decide

/-! ## The call: `extract_snp_genotypes`

What these are about: the skill reads a genotype off a consumer export whose
strand is not recorded, and has to decide how many copies of the risk allele
it represents. Getting that backwards inverts every score downstream.
-/

/-- The genotype is a call the SNP could actually produce: both bases are the
reference or risk allele, or both are their complements. -/
def strandConsistent (s : Snp) : Genotype → Bool
  | Genotype.noCall => false
  | Genotype.pair x y =>
    ((x == s.refAllele || x == s.riskAllele) && (y == s.refAllele || y == s.riskAllele))
      || ((x == s.refAllele.comp || x == s.riskAllele.comp)
          && (y == s.refAllele.comp || y == s.riskAllele.comp))

/-- How many copies of the risk allele a strand-consistent genotype carries,
read on whichever strand it is written on. For a palindromic SNP the plus
strand is the only reading available, which is the skill's documented choice. -/
def trueCopies (s : Snp) (g : Genotype) : Nat :=
  if g.has s.riskAllele then g.count s.riskAllele
  else if ambiguous s then g.count s.riskAllele
  else g.flip.count s.riskAllele

/-- **1. A homozygous reference call never carries a risk allele.** This is
the palindromic-SNP bug the skill fixed: at rs9939609 (FTO, ref T, risk A) a
`TT` call was flipped to `AA` and scored two copies. -/
theorem homRefScoresZero :
    panel.all (fun s =>
      callSnp s (Genotype.pair s.refAllele s.refAllele) == Call.found 0
        (Genotype.pair s.refAllele s.refAllele)) = true := by
  decide

/-- **2. A homozygous risk call always scores two copies, and a heterozygous
call exactly one**, on the plus strand. -/
theorem plusStrandCountsAreRight :
    panel.all (fun s =>
      (callSnp s (Genotype.pair s.riskAllele s.riskAllele)).copies == some 2
        && (callSnp s (Genotype.pair s.refAllele s.riskAllele)).copies == some 1
        && (callSnp s (Genotype.pair s.riskAllele s.refAllele)).copies == some 1) = true := by
  decide

/-- **3. A non-palindromic SNP reported on the minus strand gets the same
counts as on the plus strand.** A palindromic SNP is deliberately excluded:
its minus-strand reading is indistinguishable from its plus-strand one. -/
theorem minusStrandCountsAreRight :
    panel.all (fun s =>
      ambiguous s
        || ((callSnp s (Genotype.pair s.riskAllele.comp s.riskAllele.comp)).copies == some 2
            && (callSnp s (Genotype.pair s.refAllele.comp s.refAllele.comp)).copies == some 0
            && (callSnp s (Genotype.pair s.refAllele.comp s.riskAllele.comp)).copies
                 == some 1)) = true := by
  decide

/-- **4. The strand conversion round-trips.** For a non-palindromic SNP,
complementing the reported genotype does not change the count the skill reads
off it, so a chip that reports the opposite strand gets the same answer. -/
theorem strandFlipRoundTrips :
    allCallInputs.all (fun (s, g) =>
      ambiguous s || (callSnp s g).copies == (callSnp s g.flip).copies) = true := by
  decide

/-- **5. A count is never read off an allele the SNP does not have.** If
neither strand's reading of the genotype contains the risk allele, the skill
reports no copies — it does not manufacture one. -/
theorem noRiskAlleleNoCopies :
    allCallInputs.all (fun (s, g) =>
      g.has s.riskAllele || g.flip.has s.riskAllele
        || (callSnp s g).copies == some 0 || (callSnp s g).copies == none) = true := by
  decide

/-- **6. A scored call reports 0, 1 or 2 copies**, which is the contract
`snp_raw_score` enforces with a `ValueError`. -/
theorem copiesAreDiploid :
    allCallInputs.all (fun (s, g) =>
      match (callSnp s g).copies with
      | some k => k ≤ 2
      | none => true) = true := by
  decide

/-- **7. Every call the SNP could actually produce is scored, with the count
it carries.** Nothing a real chip can report for these SNPs falls through to
`allele_mismatch`: the strand check of rule 16 refuses bad calls without
refusing good ones. -/
theorem strandConsistentCallsAreScored :
    allCallInputs.all (fun (s, g) =>
      !strandConsistent s g || (callSnp s g).copies == some (trueCopies s g)) = true := by
  decide

/-- **8. The no-call and the absent SNP are distinguished**, so a failed call
is reported as a failed call and not as an untyped SNP. -/
theorem noCallIsNotFound :
    panel.all (fun s =>
      (callSnp s Genotype.noCall == Call.noCall
        && !(callSnp s Genotype.noCall).scored) = true) = true := by
  decide

/-! ## The score: `compute_nutrient_risk_scores` -/

/-- **9. Rounding the score to two decimals never changes the category.** The
category is read off the exact value, so this says the published score and the
tier beside it cannot disagree about which side of a threshold the domain is
on. -/
theorem roundingNeverChangesCategory :
    allInputs.all (fun (d, calls) =>
      let num := numerator d calls
      let den := denominator d calls
      let r := scoreDomain d calls
      r.category == Category.unknown || r.category == Category.indeterminate
        || (match r.score with
            | some h => categoryAt num den == categoryOf h
            | none => false)) = true := by
  decide

/-- **10. The published score and both ends of its range stay on the 0–10
scale** the skill documents. -/
theorem scoreInRange :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      (match r.score with
       | some h => h ≤ 1000
       | none => true)
        && (match r.scoreRange with
            | some (lo, hi) => lo ≤ 1000 && hi ≤ 1000
            | none => true)) = true := by
  decide

/-- **11. A domain is `Unknown` exactly when nothing in it was scored**, and
otherwise gets a numeric score and a range. No domain reports a category with
no data behind it, and none withholds a score it has the data for. -/
theorem unknownIffNothingTested :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      ((r.score == none) == (r.tested == 0))
        && ((r.scoreRange == none) == (r.tested == 0))
        && ((r.category == Category.unknown) == (r.tested == 0))) = true := by
  decide

/-- **12. The coverage counts account for every SNP in the domain**, so the
`n/m SNPs tested` line cannot understate how much was missed. -/
theorem coverageCountsAreComplete :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      r.tested + r.missing == d.snps.length) = true := by
  decide

/-- **13. No risk allele means the lowest score; every risk allele at two
copies means the highest.** The ends of the scale are where they should be. -/
theorem endsOfTheScale :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      (!(calls.all (fun c => c == none || c == some 0)) || r.score == none || r.score == some 0)
        && (!(calls.all (fun c => c == none || c == some 2)) || r.score == none
            || r.score == some 1000)) = true := by
  decide

/-- A pair of inputs for the same domain that differ at one SNP, where the
second has strictly more copies of the risk allele there. Everything else,
including which SNPs were tested at all, is held fixed, so the two scorings
compare like with like. -/
def moreRiskPairs : List (Domain × DomainCalls × DomainCalls) :=
  allInputs.flatMap fun (d, calls) =>
    (List.range calls.length).flatMap fun i =>
      match calls[i]? with
      | some (some k) =>
        [0, 1, 2].filterMap fun k' =>
          if k' > k then some (d, calls, calls.set i (some k')) else none
      | _ => []

theorem moreRiskPairCount : moreRiskPairs.length = 2073 := by decide

/-- **14. More copies of a risk allele never lower the score, and never lower
either end of its range.** AGENTS.md asks this of anything that combines
evidence; here it is the claim that the panel cannot be gamed by carrying
*more* of a risk variant. -/
theorem moreRiskNeverLowersScore :
    moreRiskPairs.all (fun (d, lo, hi) =>
      match (scoreDomain d lo).score, (scoreDomain d hi).score,
            (scoreDomain d lo).scoreRange, (scoreDomain d hi).scoreRange with
      | some a, some b, some (la, ha), some (lb, hb) => a ≤ b && la ≤ lb && ha ≤ hb
      | _, _, _, _ => false) = true := by
  decide

/-- The tiers in order. `indeterminate` is not among them: it is the report
declining to name a tier, not a rung between two of them, and more evidence can
move a domain onto or off it in either direction. -/
def severity : Category → Option Nat
  | Category.unknown => some 0
  | Category.low => some 1
  | Category.moderate => some 2
  | Category.elevated => some 3
  | Category.indeterminate => none

/-- More risk never softens the tier, wherever both scorings named one. -/
theorem moreRiskNeverSoftensCategory :
    moreRiskPairs.all (fun (d, lo, hi) =>
      match severity (scoreDomain d lo).category, severity (scoreDomain d hi).category with
      | some a, some b => a ≤ b
      | _, _ => true) = true := by
  decide

/-- **15. A protective copy is never counted as risk.** At rs4988235 the
skill scores `dominant_protective`: one copy of the non-persistence allele
scores the same as none, because lactase persistence is dominant. -/
theorem dominantProtectiveIgnoresHeterozygotes :
    panel.all (fun s =>
      s.inheritance != Inheritance.dominantProtective
        || (rawScore2 s.inheritance 1 == rawScore2 s.inheritance 0
            && rawScore2 s.inheritance 2 == 2)) = true := by
  decide

/-! ## The five defects, as rules

Each of these was a theorem in `Findings.lean` exhibiting a counterexample.
They are now statements about the whole input space.
-/

/-- **16. A genotype that the site cannot produce on either strand is never
scored.** It is an `allele_mismatch` with no count. `AC` at rs1801133 (MTHFR,
ref C, risk T) used to come back as one copy of 677T, normalised to `TG`,
because the risk allele was looked for base by base rather than in one strand
reading of the whole call. The converse — that every call the site *can*
produce is still scored — is rule 7, so this is not bought by refusing valid
input. -/
theorem inconsistentGenotypesAreRefused :
    allCallInputs.all (fun (s, g) =>
      g == Genotype.noCall || strandConsistent s g
        || (callSnp s g == Call.mismatch g && (callSnp s g).copies == none)) = true := by
  decide

/-- **17. A tier is named only when the untested SNPs cannot change it.**
Otherwise the domain is `Indeterminate`. A patient typed at one of the four
omega-3 SNPs, two copies, used to be reported 10.0/10 Elevated — the same
number as a patient homozygous for the risk allele at all four. -/
theorem aTierMeansTheUntestedSnpsCannotChangeIt :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      let num := numerator d calls
      let full := fullDenominator d
      let untested := untestedDenominator d calls
      r.tested == 0
        || (match severity r.category with
            | some _ => categoryAt num full == categoryAt (num + untested) full
            | none => categoryAt num full != categoryAt (num + untested) full)) = true := by
  decide

/-- The score always lies inside its own range, so the number the report prints
is never outside the window the report gives for it. -/
theorem scoreLiesInsideItsRange :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      match r.score, r.scoreRange with
      | some h, some (lo, hi) => lo ≤ h && h ≤ hi
      | none, none => true
      | _, _ => false) = true := by
  decide

/-- With full coverage the range collapses onto the score, so nothing is
reported `Indeterminate` that was fully genotyped. -/
theorem fullCoverageIsNeverIndeterminate :
    allInputs.all (fun (d, calls) =>
      let r := scoreDomain d calls
      r.missing > 0 || r.tested == 0
        || (r.category != Category.indeterminate
            && r.scoreRange == some (r.score.getD 0, r.score.getD 0))) = true := by
  decide

/-- **18. The score is a function of the genotypes and the weights, and
nothing else.** Permuting a domain's SNPs permutes its risk-count vector and
leaves the result alone. The skill accumulated the weighted sum in binary
floating point, so the same genotypes published 8.13 or 8.12 for vitamin D
depending on where rs4588 sat in the panel file. -/
def rotations (d : Domain) (calls : DomainCalls) : List (Domain × DomainCalls) :=
  (List.range d.snps.length).map fun i =>
    ({ d with snps := d.snps.rotateLeft i }, calls.rotateLeft i)

theorem scoreIsIndependentOfPanelOrder :
    allInputs.all (fun (d, calls) =>
      (rotations d calls).all fun (d', calls') =>
        scoreDomain d' calls' == scoreDomain d calls) = true := by
  decide

/-- **19. Every scored domain has positive weight behind it**, so the branch
that reported a flat zero for a domain whose weights did not add up is
unreachable. The skill now refuses a panel with a NaN, infinite or
non-positive weight, which is what used to reach that branch and report a
patient homozygous for MTHFR 677T as `Low`. The model's weights are `Nat`, so
`validate_panel`'s own check is tested rather than proved; this is the
consequence it buys. -/
theorem scoredDomainsHaveWeight :
    allInputs.all (fun (d, calls) =>
      (scoreDomain d calls).tested == 0 || denominator d calls > 0) = true := by
  decide

/-- **20. A call that is not two bases is a failed call, never a count.** It
reaches `snp_raw_score` as `None`, which that function accepts, rather than as
a third copy of the risk allele, which it rejects with an uncaught
`ValueError`. In the model every such field is `Genotype.noCall`. -/
theorem nonDiploidCallsAreFailedCalls :
    panel.all (fun s => (callSnp s Genotype.noCall).copies == none) = true := by
  decide

/-! ## Beyond the enumeration

The lemmas below are about every weight and every numerator, not only the ones
the panel can reach, so they still hold if a SNP or a weight is added to the
panel.
-/

/-- Rounding to hundredths is monotone: a larger exact numerator never
produces a smaller published score, whatever the denominator. -/
theorem monoRounding (den num num' : Nat) (h : num ≤ num') :
    roundedHundredths num den ≤ roundedHundredths num' den := by
  unfold roundedHundredths
  exact Nat.div_le_div_right (Nat.add_le_add_right (Nat.mul_le_mul_left 2000 h) den)

def tier : Category → Nat
  | Category.unknown => 0
  | Category.low => 1
  | Category.moderate => 2
  | Category.elevated => 3
  | Category.indeterminate => 0

theorem monoCategoryOf (a b : Nat) (h : a ≤ b) : tier (categoryOf a) ≤ tier (categoryOf b) := by
  unfold categoryOf tier
  by_cases ha : a < 350 <;> by_cases hb : b < 350 <;>
    by_cases ha' : a < 650 <;> by_cases hb' : b < 650 <;>
      simp [ha, hb, ha', hb'] <;> omega

/-- …and so the tier is monotone in the numerator too: more weighted risk never
produces a less severe tier. This is `moreRiskNeverSoftensCategory` without the
bound on the panel. -/
theorem monoRoundedCategory (den num num' : Nat) (h : num ≤ num') :
    tier (categoryOf (roundedHundredths num den))
      ≤ tier (categoryOf (roundedHundredths num' den)) :=
  monoCategoryOf _ _ (monoRounding den num num' h)

/-- The range cannot be empty: the low end is never above the high end,
whatever is untested. -/
theorem rangeIsOrdered (num untested full : Nat) :
    roundedHundredths num full ≤ roundedHundredths (num + untested) full :=
  monoRounding full num (num + untested) (Nat.le_add_right num untested)

end ClawBio.Nutrigx
