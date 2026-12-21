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

`monoRounding` and `monoRoundedCategory` hold for every weight and every
numerator, past anything an enumeration can reach.

Out of scope: genotype calls that are not two bases (indels, VCF multi-allelic
joins — see `Findings.lean`), file parsing, report rendering, and the figures.
-/

namespace ClawBio.Nutrigx

set_option maxRecDepth 1000000

/-! ## The input spaces -/

/-- Every panel SNP against every genotype the model covers: 16 two-base calls
plus the no-call. -/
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
`snp_raw_score` enforces with a `ValueError`. Inside the two-base model it
holds; `Findings.lean` records that the real code accepts calls that are not
two bases, and what happens then. -/
theorem copiesAreDiploid :
    allCallInputs.all (fun (s, g) =>
      match (callSnp s g).copies with
      | some k => k ≤ 2
      | none => true) = true := by
  decide

/-- **7. Every call the SNP could actually produce is scored, with the count
it carries.** Nothing a real chip can report for these SNPs falls through to
`allele_mismatch`. -/
theorem strandConsistentCallsAreScored :
    allCallInputs.all (fun (s, g) =>
      !strandConsistent s g || (callSnp s g).copies == some (trueCopies s g)) = true := by
  decide

/-- **8. The no-call and the absent SNP are distinguished**, so a failed call
is reported as a failed call and not as an untyped SNP. -/
theorem noCallIsNotFound :
    panel.all (fun s =>
      callSnp s Genotype.noCall == Call.noCall
        && !(callSnp s Genotype.noCall).scored) = true := by
  decide

/-! ## The score: `compute_nutrient_risk_scores` -/

/-- The category the exact rational score falls in, with no rounding step:
`1000 * num / den` hundredths against the 3.5 and 6.5 thresholds. -/
def exactCategory (num den : Nat) : Category :=
  if 1000 * num < 350 * den then Category.low
  else if 1000 * num < 650 * den then Category.moderate
  else Category.elevated

/-- **9. Rounding the score to two decimals never changes the category.** The
skill compares the *published* score against 3.5 and 6.5, so a score nudged
over a threshold by rounding would change the advice; none is. -/
theorem roundingNeverChangesCategory :
    allInputs.all (fun (d, calls) =>
      let num := numerator d calls
      let den := denominator d calls
      den == 0 || (scoreDomain d calls).category == exactCategory num den) = true := by
  decide

/-- **10. The published score stays on the 0–10 scale** the skill documents. -/
theorem scoreInRange :
    allInputs.all (fun (d, calls) =>
      match (scoreDomain d calls).score with
      | some h => h ≤ 1000
      | none => true) = true := by
  decide

/-- **11. A domain is `Unknown` exactly when nothing in it was scored**, and
otherwise gets a numeric score. No domain reports a category with no data
behind it, and none withholds a score it has the data for. -/
theorem unknownIffNothingTested :
    allInputs.all (fun (d, calls) =>
      ((scoreDomain d calls).score == none) == ((scoreDomain d calls).tested == 0)) = true := by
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

/-- **14. More copies of a risk allele never lower the score, and never make
the category less severe.** AGENTS.md asks this of anything that combines
evidence; here it is the claim that the panel cannot be gamed by carrying
*more* of a risk variant. -/
theorem moreRiskNeverLowersScore :
    moreRiskPairs.all (fun (d, lo, hi) =>
      match (scoreDomain d lo).score, (scoreDomain d hi).score with
      | some a, some b => a ≤ b
      | _, _ => false) = true := by
  decide

def severity : Category → Nat
  | Category.unknown => 0
  | Category.low => 1
  | Category.moderate => 2
  | Category.elevated => 3

theorem moreRiskNeverSoftensCategory :
    moreRiskPairs.all (fun (d, lo, hi) =>
      severity (scoreDomain d lo).category ≤ severity (scoreDomain d hi).category) = true := by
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

/-! ## Beyond the enumeration

The two lemmas below are about every weight and every numerator, not only the
ones the panel can reach, so they still hold if a SNP or a weight is added to
the panel.
-/

/-- Rounding to hundredths is monotone: a larger exact numerator never
produces a smaller published score, whatever the denominator. -/
theorem monoRounding (den num num' : Nat) (h : num ≤ num') :
    roundedHundredths num den ≤ roundedHundredths num' den := by
  unfold roundedHundredths
  exact Nat.div_le_div_right (Nat.add_le_add_right (Nat.mul_le_mul_left 2000 h) den)

/-- …and so the category is monotone in the numerator too: more weighted risk
never produces a less severe category. This is `moreRiskNeverSoftensCategory`
without the bound on the panel. -/
theorem monoCategoryOf (a b : Nat) (h : a ≤ b) :
    severity (categoryOf (some a)) ≤ severity (categoryOf (some b)) := by
  unfold categoryOf severity
  by_cases ha : a < 350 <;> by_cases hb : b < 350 <;>
    by_cases ha' : a < 650 <;> by_cases hb' : b < 650 <;>
      simp [ha, hb, ha', hb'] <;> omega

theorem monoRoundedCategory (den num num' : Nat) (h : num ≤ num') :
    severity (categoryOf (some (roundedHundredths num den)))
      ≤ severity (categoryOf (some (roundedHundredths num' den))) :=
  monoCategoryOf _ _ (monoRounding den num num' h)

end ClawBio.Nutrigx
