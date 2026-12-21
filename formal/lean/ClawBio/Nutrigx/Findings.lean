import ClawBio.Nutrigx.Rules

/-!
# Rules nutrigx does not keep

Each theorem here is a rule that was stated first and then turned out to be
violated, recorded with the input that breaks it rather than patched: the fixes
are nutrition-science and reporting decisions, not code tidying.

Every finding below was also reproduced against the real Python, in
`skills/nutrigx/tests/test_properties.py`, with a `@pytest.mark.xfail(strict=True)`
test that names the same input. A theorem here on its own would only say
something about the model.
-/

namespace ClawBio.Nutrigx

set_option maxRecDepth 1000000

/-! ## 1. A genotype that the SNP cannot produce is scored as a confident
heterozygous call

`extract_snp_genotypes` documents the boundary itself: "A true allele_mismatch
is when the genotype contains alleles that are neither ref nor risk (e.g.
tri-allelic or data error)". A mixed-strand genotype is exactly that — at
rs1801133 (MTHFR, ref C, risk T) the call `AC` holds `A`, which is neither C
nor T — and yet it is not a mismatch. Because the risk allele turns up after a
strand flip, the call is accepted and scored as one copy, and the flip is
applied to the other base as well, so the report prints a normalised genotype
(`TG`) that is not a call the site can make.

The rule, stated before checking: **a genotype that is not a valid plus- or
minus-strand call for the SNP is never scored.** `Rules.lean`'s
`strandConsistentCallsAreScored` is its converse, and that one holds. -/

def scoredButInconsistent : List (Snp × Genotype) :=
  allCallInputs.filter fun (s, g) =>
    g != Genotype.noCall && !strandConsistent s g && (callSnp s g).scored

/-- 162 of the 476 inputs: every panel SNP has at least six. -/
theorem inconsistentGenotypesAreScored : scoredButInconsistent.length = 162 := by decide

/-- The witness, in full: MTHFR rs1801133 reported `AC` comes back as one copy
of the 677T risk allele, normalised to `TG`. -/
theorem mthfrMixedStrandIsScoredAsHet :
    (panel.find? (fun s => s.rsid == "rs1801133")).map
      (fun s => callSnp s (Genotype.pair Base.a Base.c))
      = some (Call.found 1 (Genotype.pair Base.t Base.g)) := by
  decide

/-- Every one of them lands on exactly one risk copy, so the effect is a
systematic half-score rather than a random one. -/
theorem allInconsistentCallsScoreOne :
    scoredButInconsistent.all (fun (s, g) => (callSnp s g).copies == some 1) = true := by
  decide

/-! ## 2. One SNP out of four is enough for a maximal, definite category

`compute_nutrient_risk_scores` renormalises by the weight of the SNPs it
actually scored, so a domain with one scored SNP out of four gets the same
0–10 scale as one with four. A patient typed at only rs174546 (FADS1), with
two copies, is reported `omega3` 10.0/10, `Elevated` — the same number as a
patient homozygous for the risk allele at all four omega-3 SNPs — and the
report's advice for that tier reads "Several variants associated with lower
EPA/DHA conversion", when one variant was looked at. The coverage line
`1/4 SNPs tested` is printed beside it, but the score and the advice are not
qualified.

The rule, stated before checking: **a definite category is only reported when
every SNP in the domain was scored.** This is the same shape as
pharmgx-reporter's `Indeterminate (incomplete coverage: n/m SNPs tested)`,
which that skill emits instead of a phenotype; nutrigx has no such tier. -/

def partialButDefinite : List (Domain × DomainCalls) :=
  allInputs.filter fun (d, calls) =>
    (scoreDomain d calls).missing > 0 && (scoreDomain d calls).tested > 0

theorem partialCoverageStillGetsACategory : partialButDefinite.length = 480 := by decide

/-- The witness: omega3 typed at rs174546 alone, two copies. -/
theorem omega3SingleSnpScoresTen :
    (domains.find? (fun d => d.name == "omega3")).map
      (fun d => scoreDomain d [some 2, none, none, none])
      = some { score := some 1000, category := Category.elevated,
               tested := 1, missing := 3 } := by
  decide

/-- Worse: the same domain typed at one SNP can reach a *more* severe category
than the full genotype of a patient who carries that variant and nothing else.
Coverage is not evidence of absence, and the score treats it as evidence of
absence of the untested SNPs' protection — or, here, of their risk. -/
theorem partialCoverageCanOutrankFullCoverage :
    (domains.find? (fun d => d.name == "omega3")).map
      (fun d => (severity (scoreDomain d [some 2, none, none, none]).category,
                 severity (scoreDomain d [some 2, some 0, some 0, some 0]).category))
      = some (3, 1) := by
  decide

/-! ## 3. The published score's last digit is not determined by the arithmetic

The score is `round((weighted_sum / max_possible) * 10, 2)` in binary floating
point. Eight of the 780 inputs have an exact value that is a tie at the third
decimal, so which way the last digit goes is decided by the accumulated
floating-point error in `weighted_sum`, not by the metric. Two of the eight
round in the opposite direction from the other six, and reordering the rows of
the SNP panel — the panel is a JSON *list*, and `--panel` accepts any order —
changes the published score of the same genotypes by 0.01.

The rule, stated before checking: **the published score is a function of the
genotypes and the weights, and nothing else.** No category changes on the
shipped panel, because no exact score comes within 0.005 of 3.5 or 6.5; a new
SNP or weight could put one there. -/

def exactTies : List (Domain × DomainCalls) :=
  allInputs.filter fun (d, calls) =>
    let num := numerator d calls
    let den := denominator d calls
    den > 0 && 2000 * num % (2 * den) == den

theorem scoresLandOnExactTies : exactTies.length = 8 := by decide

/-- Vitamin D typed at rs2228570 het and the two others homozygous risk: the
exact score is 8.125 and the skill publishes 8.13, while vitamin D at
`(0, 1, 1)` is an exact 3.125 and the skill publishes 3.12. Both are ties, and
they are broken in opposite directions. -/
theorem vitaminDTiesExactly :
    (domains.find? (fun d => d.name == "vitamin_d")).map
      (fun d => (1000 * numerator d [some 1, some 2, some 2],
                 denominator d [some 1, some 2, some 2]))
      = some (260000, 320) := by
  decide

/-! ## 4. A call that is not two bases breaks `snp_raw_score`'s contract

`clean_genotype` accepts up to 32 bases, because a VCF call joins REF and ALT
alleles and an indel can be several of them. `extract_snp_genotypes` then
counts risk alleles with `str.count`, which has no diploid bound, and
`snp_raw_score` raises `ValueError` on anything but 0, 1, 2 or `None` — it is
not caught anywhere, so one such row aborts the whole report.

The model's `Genotype` is two bases, so `Rules.lean`'s `copiesAreDiploid` is
true of it by construction. The counting rule generalised to any number of
bases is not. -/

def countIn (bases : List Base) (x : Base) : Nat :=
  (bases.filter (fun b => b == x)).length

/-- A VCF genotype of `1/1/1` at rs1801133 parses to `TTT` and counts three
copies, which `snp_raw_score` refuses. -/
theorem triploidCallCountsThree : countIn [Base.t, Base.t, Base.t] Base.t = 3 := by decide

/-! ## 5. A domain with no weight behind it is reported as `Low`, not `Unknown`

`compute_nutrient_risk_scores` branches on `max_possible > 0`, and reaches
`score = 0.0` whenever that is false but something was scored. On the shipped
panel every weight is at least 0.40, so the branch is unreachable; with a
custom `--panel` it is not, and a weight that is `NaN` reaches it too, because
`nan > 0` is `False`. A patient homozygous for MTHFR 677T with a `NaN` weight
is reported `folate` 0.0, `Low`.

The rule, stated before checking: **a score of zero means risk alleles were
looked for and not found.** -/

/-- A domain shaped like the shipped panel but with no weight on its SNP.
Nothing in `Panel.lean` can produce this; it is here to show which branch the
Python takes. -/
def zeroWeightDomain : Domain :=
  { name := "folate",
    snps := [⟨"rs1801133", "MTHFR", Base.c, Base.t, 0, Inheritance.additive⟩] }

/-- Homozygous risk, no weight: scored, and reported `Low` with a score of
zero rather than `Unknown`. -/
theorem zeroWeightHomRiskIsLow :
    scoreDomain zeroWeightDomain [some 2]
      = { score := some 0, category := Category.low, tested := 1, missing := 0 } := by
  decide

end ClawBio.Nutrigx
