-- pharmgx-reporter
import ClawBio.Pharmgx.Call
import ClawBio.Pharmgx.Rules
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
import ClawBio.Equity.Findings
import ClawBio.Equity.Rows

-- sample-qc-triage
import ClawBio.SampleQc.Rules
import ClawBio.SampleQc.Findings
import ClawBio.SampleQc.Table

/-!
Every proof module in this directory, so that `lake build` with no target
checks all of them and `formal/scripts/audit_axioms.lean` sees every theorem.

One `Rules` module per skill holds the claims; one `Findings` module, where
there is one, holds a defect of the Python as a theorem exhibiting the
counterexample, so the proof fails the day the defect is fixed. The `Table`,
`Json` and `Rows` modules only render the input space for the conformance
tests in `tests/formal/`.
-/
