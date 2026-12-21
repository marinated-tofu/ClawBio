import ClawBio.Nutrigx.Calls

/-!
# The nutrient risk score, in Lean

A mirror of `snp_raw_score` and `compute_nutrient_risk_scores` in
`skills/nutrigx/score_variants.py`.

The input to a domain is one risk-allele count per SNP of that domain, in panel
order: `none` means the SNP was not scored (`not_tested`, `no_call` or
`allele_mismatch` — `compute_nutrient_risk_scores` treats all three the same,
counting them as `missing`), and `some k` means a `found` call with k copies of
the risk allele.

**All arithmetic is on `Nat` in fixed units.** The Python does

    score = round((weighted_sum / max_possible) * 10, 2)

in binary floating point. Weights are whole hundredths and a raw SNP score is
0, 0.5 or 1, so the exact value of `(weighted_sum / max_possible) * 10` is the
rational `10 * num / den` with

* `num = Σ raw2ᵢ * weightᵢ`, `raw2ᵢ ∈ {0, 1, 2}` being twice the raw score;
* `den = Σ 2 * weightᵢ` over the scored SNPs.

Modelling that on `Float` would make the theorems in `Rules.lean` statements
about IEEE-754 rather than about the metric. The cost of keeping it exact is
that the model and the code can disagree in the last published digit;
`Findings.lean` records the two inputs where they do, and why that is the
code's problem and not the model's.
-/

namespace ClawBio.Nutrigx

/-- One SNP's contribution to its domain: `none` when the call was not
`found`. -/
abbrev DomainCalls := List (Option Nat)

/-- `snp_raw_score`, in halves so it stays on `Nat`: 0, 1 or 2 is 0.0, 0.5 or
1.0. `dominant_protective` is lactase persistence at rs4988235, where any
non-risk copy is protective. -/
def rawScore2 : Inheritance → Nat → Nat
  | Inheritance.dominantProtective, k => if k == 2 then 2 else 0
  | Inheritance.additive, k => k

/-- `compute_nutrient_risk_scores`'s category labels. -/
inductive Category where
  | low
  | moderate
  | elevated
  /-- No SNP of the domain was scored: the skill reports a `None` score. -/
  | unknown
  deriving DecidableEq, Repr

structure DomainResult where
  /-- The published score in hundredths of a point on the 0–10 scale, or
      `none` for a domain with no data. -/
  score : Option Nat
  category : Category
  tested : Nat
  missing : Nat
  deriving DecidableEq, Repr

/-- `weighted_sum * 2 * 100`: the numerator of the exact weighted sum. -/
def numerator (d : Domain) (calls : DomainCalls) : Nat :=
  ((d.snps.zip calls).filterMap fun (s, c) =>
    c.map fun k => rawScore2 s.inheritance k * s.weight).sum

/-- `max_possible * 2 * 100`. -/
def denominator (d : Domain) (calls : DomainCalls) : Nat :=
  ((d.snps.zip calls).filterMap fun (s, c) =>
    c.map fun _ => 2 * s.weight).sum

def testedCount (calls : DomainCalls) : Nat := (calls.filter Option.isSome).length

def missingCount (calls : DomainCalls) : Nat := (calls.filter Option.isNone).length

/-- `round((weighted_sum / max_possible) * 10, 2)` in hundredths, rounding
halves away from zero. The exact value is `1000 * num / den` hundredths; the
Python rounds the nearest `Float` to that instead, which is the same answer
except at an exact half (`Findings.lean`). -/
def roundedHundredths (num den : Nat) : Nat := (2000 * num + den) / (2 * den)

/-- `score < 3.5` / `< 6.5`, on the published (rounded) score, as the Python
compares it. -/
def categoryOf : Option Nat → Category
  | none => Category.unknown
  | some h => if h < 350 then Category.low
              else if h < 650 then Category.moderate
              else Category.elevated

def scoreDomain (d : Domain) (calls : DomainCalls) : DomainResult :=
  let den := denominator d calls
  let t := testedCount calls
  let m := missingCount calls
  let score :=
    if den > 0 then some (roundedHundredths (numerator d calls) den)
    else if t == 0 && m > 0 then none
    else some 0
  { score := score, category := categoryOf score, tested := t, missing := m }

/-! ## Writing a result out as Python does -/

def Category.name : Category → String
  | Category.low => "Low"
  | Category.moderate => "Moderate"
  | Category.elevated => "Elevated"
  | Category.unknown => "Unknown"

/-- `f"{tested}/{total} SNPs tested"`. -/
def coverage (r : DomainResult) : String :=
  s!"{r.tested}/{r.tested + r.missing} SNPs tested"

/-- Every risk-count vector for a domain: not scored, 0, 1 or 2 copies per
SNP. -/
def inputsFor (d : Domain) : List DomainCalls :=
  d.snps.foldl
    (fun acc _ => acc.flatMap fun pre =>
      [none, some 0, some 1, some 2].map fun c => pre ++ [c])
    [[]]

/-- Every domain paired with every one of its risk-count vectors: the whole
space the scoring rules in `Rules.lean` are proved over. -/
def allInputs : List (Domain × DomainCalls) :=
  domains.flatMap fun d => (inputsFor d).map fun calls => (d, calls)

end ClawBio.Nutrigx
