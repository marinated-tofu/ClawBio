import ClawBio.Chunks

-- pharmgx-reporter
import ClawBio.Pharmgx.Call
import ClawBio.Pharmgx.Rules
import ClawBio.Pharmgx.Cpic
import ClawBio.Pharmgx.Agreement
import ClawBio.Pharmgx.Disclosure
import ClawBio.Pharmgx.Coverage
import ClawBio.Pharmgx.Dpyd
import ClawBio.Pharmgx.Findings

-- cnv-acmg-classifier
import ClawBio.Cnv.Combine
import ClawBio.Cnv.Rules
import ClawBio.Cnv.Monotone

-- marker-dominance-mapper
import ClawBio.Marker.Rules
import ClawBio.Marker.Findings
import ClawBio.Marker.Table

-- gwas-prs
import ClawBio.Prs.Rules
import ClawBio.Prs.Findings
import ClawBio.Prs.Json

-- nutrigx
import ClawBio.Nutrigx.Rules
import ClawBio.Nutrigx.Findings
import ClawBio.Nutrigx.Table

-- crispr-screen-triage
import ClawBio.Crispr.Rules
import ClawBio.Crispr.Findings
import ClawBio.Crispr.Table

-- equity-scorer
import ClawBio.Equity.Rules
import ClawBio.Equity.Monotone
import ClawBio.Equity.Order
import ClawBio.Equity.Fixed
import ClawBio.Equity.Rows

-- sample-qc-triage
import ClawBio.SampleQc.Rules
import ClawBio.SampleQc.Table

-- prs-applicability-gate
import ClawBio.PrsGate.Rules
import ClawBio.PrsGate.Order
import ClawBio.PrsGate.ReasonCodes
import ClawBio.PrsGate.FailedCodes
import ClawBio.PrsGate.PassingCodes
import ClawBio.PrsGate.Scope
import ClawBio.PrsGate.Table

-- prs-abstain
import ClawBio.PrsAbstain.Rules
import ClawBio.PrsAbstain.Table

-- clinical-variant-reporter
import ClawBio.Acmg.Rules
import ClawBio.Acmg.Enumerated
import ClawBio.Acmg.Frequency
import ClawBio.Acmg.Table

-- variant-annotation
import ClawBio.VariantAnn.Rules
import ClawBio.VariantAnn.Table

-- claw-methylation-cycle
import ClawBio.Methylation.Rules
import ClawBio.Methylation.Table

-- clinical-variant-prioritizer
import ClawBio.VariantPrioritizer.Rules
import ClawBio.VariantPrioritizer.Table

-- genome-compare
import ClawBio.GenomeCompare.Rules
import ClawBio.GenomeCompare.Findings
import ClawBio.GenomeCompare.Table

-- rare-high-impact-variants
import ClawBio.RareHighImpact.Rules
import ClawBio.RareHighImpact.Table

/-!
Every proof module in this directory, so that `lake build` with no target
checks all of them and `formal/scripts/audit_axioms.lean` sees every theorem.

One `Rules` module per skill holds the claims. A `Findings` module held each
defect of the Python as a theorem exhibiting its counterexample, so the proof
would fail the day the defect was fixed. They are all fixed now: where a
`Findings` module survives it holds the same inputs as regression theorems
about the corrected behaviour, and where every counterexample became trivial
the module was deleted. The `Table`, `Json` and `Rows` modules only render the
input space for the conformance tests in `tests/formal/`.
-/
