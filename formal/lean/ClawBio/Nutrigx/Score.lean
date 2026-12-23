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

**All arithmetic is on `Nat` in fixed units**, as the Python's now is. Weights
are whole hundredths and a raw SNP score is 0, 0.5 or 1, so the exact value of
`(weighted_sum / max_possible) * 10` is the rational `10 * num / den` with

* `num = Σ raw2ᵢ * weightᵢ`, `raw2ᵢ ∈ {0, 1, 2}` being twice the raw score;
* `den = Σ 2 * weightᵢ` over the scored SNPs.

The skill accumulates that sum as a `Fraction` and rounds half up at the end.
It used to accumulate in binary floating point, which made the last published
digit depend on the order of the rows in the panel.

A domain whose untested SNPs could still change its category is reported
`Indeterminate`. The category is decided by scoring the domain twice over its
*full* weight — every untested SNP at 0 copies, then every untested SNP at 2 —
and seeing whether the two ends agree.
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
  /-- Some SNPs of the domain were scored, but the ones that were not could
      still move it across a threshold. -/
  | indeterminate
  /-- No SNP of the domain was scored: the skill reports a `None` score. -/
  | unknown
  deriving DecidableEq, Repr

structure DomainResult where
  /-- The published score in hundredths of a point on the 0–10 scale, or
      `none` for a domain with no data. Over the scored SNPs' weight only, so
      for a partly covered domain it is not a rating of the domain. -/
  score : Option Nat
  category : Category
  /-- Where the domain could land once every SNP is typed, in hundredths:
      the same weighted sum over the domain's full weight with the untested
      SNPs at 0 copies, then at 2. -/
  scoreRange : Option (Nat × Nat)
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

/-- `domain_weight * 2`: the weight of every SNP of the domain, called or not. -/
def fullDenominator (d : Domain) : Nat := (d.snps.map (fun s => 2 * s.weight)).sum

/-- `untested_weight * 2`. -/
def untestedDenominator (d : Domain) (calls : DomainCalls) : Nat :=
  ((d.snps.zip calls).filterMap fun (s, c) =>
    match c with
    | none => some (2 * s.weight)
    | some _ => none).sum

def testedCount (calls : DomainCalls) : Nat := (calls.filter Option.isSome).length

def missingCount (calls : DomainCalls) : Nat := (calls.filter Option.isNone).length

/-- `_round_half_up((weighted_sum / max_possible) * 10)` in hundredths. The
exact value is `1000 * num / den` hundredths, so rounding halves up is
`(2000 * num + den) / (2 * den)` floored. -/
def roundedHundredths (num den : Nat) : Nat := (2000 * num + den) / (2 * den)

/-- `_category`: the tier of an exact 0–10 score, given as `num / den`
hundredths of the 0–1000 scale. The Python compares the *exact* value against
3.5 and 6.5, not the rounded one. -/
def categoryAt (num den : Nat) : Category :=
  if 1000 * num < 350 * den then Category.low
  else if 1000 * num < 650 * den then Category.moderate
  else Category.elevated

/-- The tier of a score already rounded to hundredths. The skill does not use
this — it compares the exact value — but `Rules.lean` needs it to say that the
published digits and the tier agree. -/
def categoryOf (h : Nat) : Category :=
  if h < 350 then Category.low else if h < 650 then Category.moderate else Category.elevated

def scoreDomain (d : Domain) (calls : DomainCalls) : DomainResult :=
  let num := numerator d calls
  let den := denominator d calls
  let full := fullDenominator d
  let untested := untestedDenominator d calls
  let t := testedCount calls
  let m := missingCount calls
  if t == 0 then
    { score := none, category := Category.unknown, scoreRange := none,
      tested := t, missing := m }
  else
    -- validate_panel guarantees every weight is positive, so `den > 0` here.
    { score := some (roundedHundredths num den),
      category :=
        if categoryAt num full == categoryAt (num + untested) full then
          categoryAt num den
        else
          Category.indeterminate,
      scoreRange := some (roundedHundredths num full,
                          roundedHundredths (num + untested) full),
      tested := t, missing := m }

/-! ## Writing a result out as Python does -/

def Category.name : Category → String
  | Category.low => "Low"
  | Category.moderate => "Moderate"
  | Category.elevated => "Elevated"
  | Category.indeterminate => "Indeterminate"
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
