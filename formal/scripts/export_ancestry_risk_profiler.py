"""Export ancestry-risk-profiler's gating layer to Lean, and its space to JSON.

Two products, both derived by *running* the shipped code rather than by reading
it:

* `formal/lean/ClawBio/AncestryGate/Constants.lean` — the coverage gate, the two
  confidence-band boundaries and the abstention cutoff, each found by putting the
  shipped functions through a grid and recording where their answer changes. The
  coverage gate is found by building panels of 0, 1, 2, ... informative markers
  and asking the real `infer_ancestry` which of them it refuses; the band
  boundaries by scanning `confidence_band` over hundredths of a log-likelihood
  unit; the abstention cutoff by scanning the real
  `_get_risks_with_confidence_gating`. A constant moved in the module reaches the
  proofs without being retyped.

* `formal/ancestry-risk-profiler/expected.generated.json` — every input of the
  two modelled spaces with the answer expected for it. The expectations are a
  restatement of the gate, written against the exported constants and
  independent of both the skill's functions and the Lean model, so that
  `tests/formal/test_ancestry_risk_profiler_conformance.py` replaying them
  through the real functions compares two encodings rather than the code with
  itself, and `formal/scripts/ancestry_risk_profiler_table.lean --check` ties the
  same file to the model.

Scope: the gating layer only — the coverage gate, the confidence band read off
the gap between the top two likelihoods, and the abstention. The ancestry
estimation itself (the per-marker Hardy-Weinberg likelihood, the softmax, the
Wright Fst of a panel row) is not modelled; see the Lean module header.

Usage: python formal/scripts/export_ancestry_risk_profiler.py [--check]
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "ancestry-risk-profiler" / "ancestry_risk_profiler.py"
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "AncestryGate" / "Constants.lean"
JSON_OUT = ROOT / "formal" / "ancestry-risk-profiler" / "expected.generated.json"

GAP_SCALE = 100
POSTERIOR_SCALE = 10_000

AIM_ROW = {"ref": "A", "alt": "G", "AFR": 0.9, "AMR": 0.1, "EAS": 0.1, "EUR": 0.1,
           "SAS": 0.1}


def load():
    spec = importlib.util.spec_from_file_location("ancestry_risk_profiler", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["ancestry_risk_profiler"] = module
    spec.loader.exec_module(module)
    return module


def panel_of(n: int) -> tuple[dict, dict]:
    panel = {f"rs{i}": dict(AIM_ROW) for i in range(n)}
    genotypes = {f"rs{i}": "AG" for i in range(n)}
    return panel, genotypes


def derive_coverage_gate(m) -> int:
    """The smallest informative-marker count `infer_ancestry` does not refuse.

    Found by running it, not by reading `MIN_AIM_COVERAGE`: a panel of k
    identical informative rows is built for each k and the real function asked.
    """
    if not m.is_aim(AIM_ROW):
        raise SystemExit("the probe panel row no longer clears the Fst floor")
    refused: list[int] = []
    accepted: list[int] = []
    for k in range(0, 101):
        panel, genotypes = panel_of(k)
        try:
            m.infer_ancestry(genotypes, panel)
        except m.InsufficientCoverageError:
            refused.append(k)
        else:
            accepted.append(k)
    if not refused or not accepted:
        raise SystemExit(f"the coverage gate is not in 0..100: refused={refused[:3]}")
    gate = min(accepted)
    if refused != list(range(gate)) or accepted != list(range(gate, 101)):
        raise SystemExit(f"the coverage gate is not a single step at {gate}")
    return gate


def derive_band_boundaries(m) -> tuple[int, int]:
    """(the gap above which a call is high, the gap at which it becomes medium).

    Both in hundredths, found by scanning the real `confidence_band`. The high
    boundary is recorded as the last gap that is still not high and the medium
    one as the first gap that is not low, so the two are read in the spelling the
    model states them in — `> high`, `>= medium`.
    """
    bands = {}
    for hundredths in range(0, 20_001):
        bands[hundredths] = m.confidence_band(hundredths / GAP_SCALE)
    if bands[0] != "low" or bands[20_000] != "high":
        raise SystemExit(f"the band scan does not span the boundaries: {bands[0]}, {bands[20000]}")
    first_medium = min(h for h, b in bands.items() if b != "low")
    first_high = min(h for h, b in bands.items() if b == "high")
    for h, b in bands.items():
        want = "high" if h >= first_high else ("medium" if h >= first_medium else "low")
        if b != want:
            raise SystemExit(f"the bands are not monotone in the gap: {h} is {b}, not {want}")
    return first_high - 1, first_medium


def derive_abstain_cutoff(m) -> int:
    """The smallest top posterior, in ten-thousandths, that is still scored.

    Found by running the real `_get_risks_with_confidence_gating` on a
    low-confidence result at each posterior on a grid.
    """
    scored = []
    for ten_thousandths in range(0, POSTERIOR_SCALE + 1):
        risks, note = gate_scoring(m, "low", ten_thousandths)
        if risks is not None:
            scored.append(ten_thousandths)
    if not scored or scored[0] == 0:
        raise SystemExit("the abstention cutoff is not inside the probe grid")
    cutoff = scored[0]
    if scored != list(range(cutoff, POSTERIOR_SCALE + 1)):
        raise SystemExit(f"the abstention is not a single step at {cutoff}")
    return cutoff


def gate_scoring(m, confidence: str, posterior_ten_thousandths: int,
                 overridden: bool = False):
    """The real `_get_risks_with_confidence_gating`, as (risks or None, note).

    `None` for the risks means it abstained: an empty list and a note that says
    scoring was not performed.
    """
    result = {
        "inferred_ancestry": "EUR",
        "confidence": confidence,
        "overridden": overridden,
        "posterior": {"EUR": posterior_ten_thousandths / POSTERIOR_SCALE},
    }
    risks, note = m._get_risks_with_confidence_gating({}, result, {"associations": []})
    abstained = note is not None and "not performed" in note
    return (None if abstained else risks), note


def derive(m) -> dict:
    high, medium = derive_band_boundaries(m)
    return {
        "coverage_gate": derive_coverage_gate(m),
        "high_gap": high,
        "medium_gap": medium,
        "abstain_below": derive_abstain_cutoff(m),
        "fst_floor_thousandths": int(round(m.MIN_AIM_FST * 1000)),
        "populations": list(m.SUPERPOPULATIONS),
    }




def render_lean(m) -> str:
    d = derive(m)
    pops = d["populations"]
    lines = [
        "-- Generated by formal/scripts/export_ancestry_risk_profiler.py from",
        "-- skills/ancestry-risk-profiler/ancestry_risk_profiler.py. Do not edit.",
        "--",
        "-- Every constant below was found by running the shipped code over a grid and",
        "-- recording where its answer changes, not by reading the module's literals:",
        "-- the coverage gate from the real `infer_ancestry` refusing panels of k",
        "-- informative markers, the band boundaries from `confidence_band`, and the",
        "-- abstention cutoff from `_get_risks_with_confidence_gating`.",
        "",
        "namespace ClawBio.AncestryGate",
        "",
        "/-- The five 1000G super-populations the panel distinguishes. -/",
        "inductive Pop where",
    ]
    lines += [f"  | {p.lower()}" for p in pops]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "def allPops : List Pop :=",
        "  [" + ", ".join(f"Pop.{p.lower()}" for p in pops) + "]",
        "",
        "def popName : Pop → String",
    ]
    lines += [f'  | Pop.{p.lower()} => "{p}"' for p in pops]
    lines += [
        "",
        "/-- `MIN_AIM_COVERAGE`: the number of ancestry-informative panel hits below",
        "    which `infer_ancestry` refuses outright. Derived: panels of 0 .. 100",
        f"    informative markers were put through the real function and exactly",
        f"    0 .. {d['coverage_gate'] - 1} were refused. -/",
        f"def minCoverage : Nat := {d['coverage_gate']}",
        "",
        "/-- The log-likelihood gap, in hundredths of a unit, **above** which a call is",
        "    high confidence. Strict: a gap of exactly this much is medium. -/",
        f"def highGap : Int := {d['high_gap']}",
        "",
        "/-- The gap, in hundredths, **at or above** which a call is medium rather than",
        "    low. Not strict: a gap of exactly this much is medium, which is what",
        "    SKILL.md's `LL gap < 15 units` documents. -/",
        f"def mediumGap : Int := {d['medium_gap']}",
        "",
        "/-- `LOW_POSTERIOR_ABSTAIN`, in ten-thousandths. A low-confidence call whose top",
        "    posterior is **below** this abstains from disease risk scoring; at or above",
        "    it, scoring goes ahead with a caveat. Ten-thousandths is exact: the shipped",
        "    code rounds every posterior to four decimal places. -/",
        f"def abstainBelow : Int := {d['abstain_below']}",
        "",
        "/-- `MIN_AIM_FST` in thousandths. Carried for the record only: which panel rows",
        "    are informative is outside the model. -/",
        f"def fstFloorThousandths : Int := {d['fst_floor_thousandths']}",
        "",
        "end ClawBio.AncestryGate",
        "",
    ]
    return "\n".join(lines)




def hits_grid(d: dict) -> list[int]:
    gate = d["coverage_gate"]
    return [0, 1, gate - 1, gate, gate + 1, 100]


def gap_grid(d: dict) -> list[int]:
    lo, hi = d["medium_gap"], d["high_gap"]
    return [0, lo - 1, lo, lo + 1, hi - 1, hi, hi + 1, 20_000]


def posterior_grid(d: dict) -> list[int]:
    c = d["abstain_below"]
    return [0, c - 1, c, c + 1, POSTERIOR_SCALE]


def band_of(d: dict, gap: int) -> str:
    """`confidence_band`. A restatement, in hundredths."""
    if gap > d["high_gap"]:
        return "high"
    if gap >= d["medium_gap"]:
        return "medium"
    return "low"


def expected_gate(d: dict, override: bool, hits: int, gap: int, posterior: int) -> dict:
    """The gating layer's whole answer. A restatement."""
    if override:
        return {"outcome": "decided", "confidence": "user-supplied", "coverage": 0,
                "scoring": "scored", "note": False}
    if hits < d["coverage_gate"]:
        return {"outcome": "refused", "confidence": None, "coverage": None,
                "scoring": None, "note": False}
    band = band_of(d, gap)
    if band != "low":
        return {"outcome": "decided", "confidence": band, "coverage": hits,
                "scoring": "scored", "note": False}
    if posterior < d["abstain_below"]:
        return {"outcome": "decided", "confidence": band, "coverage": hits,
                "scoring": "abstained", "note": True}
    return {"outcome": "decided", "confidence": band, "coverage": hits,
            "scoring": "scored_with_caveat", "note": True}


LL_GRID = [0, -1500, -5000, -5001]


def top_two(lls: list[int]) -> tuple[int, int]:
    s = sorted(lls, reverse=True)
    return s[0], s[1]




def _row(fields: list[tuple[str, str]]) -> str:
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def _bool(value: bool) -> str:
    return "true" if value else "false"


def _q(value: str | None) -> str:
    return "null" if value is None else '"' + value + '"'


def json_rows(m) -> list[str]:
    d = derive(m)
    rows: list[str] = []

    for override in (False, True):
        for hits in hits_grid(d):
            for gap in gap_grid(d):
                for posterior in posterior_grid(d):
                    want = expected_gate(d, override, hits, gap, posterior)
                    rows.append(_row([
                        ("space", '"gate"'),
                        ("override", _bool(override)),
                        ("hits", str(hits)),
                        ("gap_hundredths", str(gap)),
                        ("top_posterior_ten_thousandths", str(posterior)),
                        ("outcome", '"' + want["outcome"] + '"'),
                        ("confidence", _q(want["confidence"])),
                        ("coverage", _num(want["coverage"])),
                        ("scoring", _q(want["scoring"])),
                        ("note", _bool(want["note"])),
                    ]))

    pops = d["populations"]
    for a in LL_GRID:
        for b in LL_GRID:
            for c in LL_GRID:
                for e in LL_GRID:
                    for f in LL_GRID:
                        lls = [a, b, c, e, f]
                        best, second = top_two(lls)
                        gap = best - second
                        rows.append(_row([
                            ("space", '"likelihoods"'),
                            ("log_likelihood_hundredths",
                             "[" + ",".join(str(x) for x in lls) + "]"),
                            ("populations",
                             "[" + ",".join('"' + p + '"' for p in pops) + "]"),
                            ("top_hundredths", str(best)),
                            ("second_hundredths", str(second)),
                            ("gap_hundredths", str(gap)),
                            ("band", '"' + band_of(d, gap) + '"'),
                        ]))
    return rows


def render_json(m) -> str:
    return "[" + ",\n".join(json_rows(m)) + "]\n"


def main() -> None:
    m = load()
    products = [(LEAN_OUT, render_lean(m)), (JSON_OUT, render_json(m))]
    if "--check" in sys.argv:
        stale = [
            str(path)
            for path, text in products
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit("stale, run python formal/scripts/export_ancestry_risk_profiler.py: "
                     + ", ".join(stale))
        for path, _ in products:
            print(f"{path} is up to date")
        return
    for path, text in products:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
