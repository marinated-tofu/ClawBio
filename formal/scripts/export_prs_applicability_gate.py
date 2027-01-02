"""Export prs-applicability-gate's reason codes and calibration to Lean, and
write the model's input space for the conformance test.

Two outputs:

* ``formal/lean/ClawBio/PrsGate/Codes.lean`` — the 22 reason codes as an
  inductive type and the five numeric calibration parameters, read out of the
  shipped module and ``config/calibration.yaml`` by *importing* them rather
  than by retyping them. A code renamed, added or removed in the Python
  changes this file, and a gate whose codes the Lean model names by hand then
  stops compiling.
* ``formal/prs-applicability-gate/expected.generated.json`` — every input of
  the Lean model's space (see ``ClawBio/PrsGate/Gates.lean``) with the
  decision expected for it: status, primary reason code, reason codes, the
  four ``allowed_claims`` entries and all twelve trace rows.
  ``tests/formal/test_prs_applicability_gate_conformance.py`` builds a real
  gate input for each row and requires the shipped ``evaluate`` to agree.

The expected outputs here are a **transcription of the Lean model**, not of
the skill: that is what makes the conformance test a test. The transcription
and the Lean model are kept in step by ``ClawBio/PrsGate/Table.lean``, whose
``--check`` mode re-renders this file from the model itself and fails if a
single byte differs. So the chain is

    Lean model  ==(Table.lean --check)==  this file  ==(pytest)==  the skill

and no link can move on its own.

Usage:

    python formal/scripts/export_prs_applicability_gate.py            # write both
    python formal/scripts/export_prs_applicability_gate.py --check    # fail if stale
    python formal/scripts/export_prs_applicability_gate.py --counts   # non-vacuity counts
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "skills" / "prs-applicability-gate" / "prs_applicability_gate.py"
OUT_LEAN = ROOT / "formal" / "lean" / "ClawBio" / "PrsGate" / "Codes.lean"
OUT_JSON = ROOT / "formal" / "prs-applicability-gate" / "expected.generated.json"


def _load():
    spec = importlib.util.spec_from_file_location("prs_applicability_gate_export", SRC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The Lean constructor for each reason code. Every code of REASON_CODES must
# appear here and vice versa: a code added to the Python without a Lean name
# fails this script rather than quietly dropping out of the model.
LEAN_NAMES = {
    "INVALID_GATE_INPUT": "invalidGateInput",
    "UNSUPPORTED_SCORE_FORMAT": "unsupportedScoreFormat",
    "SCORE_FORMAT_UNVERIFIED": "scoreFormatUnverified",
    "BUILD_UNRESOLVED": "buildUnresolved",
    "ALLELE_HARMONIZATION_FAILED": "alleleHarmonizationFailed",
    "LOW_SCOREABILITY": "lowScoreability",
    "SCOREABILITY_UNVERIFIED": "scoreabilityUnverified",
    "PALINDROMIC_VARIANT_UNRESOLVED": "palindromicVariantUnresolved",
    "VARIANTS_MISSING": "variantsMissing",
    "DUPLICATE_OR_CONFLICTING_VARIANTS": "duplicateOrConflictingVariants",
    "SEX_POPULATION_MISMATCH": "sexPopulationMismatch",
    "SEX_NOT_PROVIDED": "sexNotProvided",
    "SEX_EVALUATION_UNVERIFIED": "sexEvaluationUnverified",
    "METADATA_CONTRADICTION": "metadataContradiction",
    "EVALUATION_METADATA_UNAVAILABLE": "evaluationMetadataUnavailable",
    "TARGET_REFERENCE_UNRESOLVED": "targetReferenceUnresolved",
    "NO_RELEVANT_EVALUATION": "noRelevantEvaluation",
    "EVALUATION_NOT_INFORMATIVE": "evaluationNotInformative",
    "REFERENCE_DISTRIBUTION_UNAVAILABLE": "referenceDistributionUnavailable",
    "REFERENCE_SENSITIVE": "referenceSensitive",
    "REFERENCE_SENSITIVITY_UNVERIFIED": "referenceSensitivityUnverified",
}

# (Lean name, config path, scale, doc). `scale` is what the natural unit is
# multiplied by to reach the integer Lean carries.
CONFIG_PARAMS = [
    ("rMin", ("scoreability", "r_min"), 100,
     "G5 fails when scoreability.r is below this (`r < r_min`), in hundredths"),
    ("maxMismatchFraction", ("allele_harmonisation", "max_mismatch_fraction"), 10000,
     "G4 fails when the located variants' mismatch fraction exceeds this "
     "(`mm > cut`), in ten-thousandths"),
    ("minSites", ("placement", "min_sites"), 1,
     "G8 requires at least this many placement sites before a RESOLVED status is believed"),
    ("minStability", ("placement", "min_stability"), 100,
     "G8 requires at least this placement stability, in hundredths"),
    ("referenceInterval", ("reference_distribution", "interval"), 1000,
     "G12's percentile intervals are reported at this level, in thousandths"),
]


def scaled(value: float, scale: int) -> int:
    exact = value * scale
    if abs(exact - round(exact)) > 1e-9:
        raise SystemExit(f"calibration value {value} is not an exact multiple of 1/{scale}")
    return round(exact)


def render_lean() -> str:
    gate = _load()
    codes = list(gate.REASON_CODES)
    unknown = [c for c in codes if c not in LEAN_NAMES]
    stale = [c for c in LEAN_NAMES if c not in codes]
    if unknown or stale:
        raise SystemExit(
            "REASON_CODES and this script's LEAN_NAMES disagree. "
            f"new in the Python: {unknown}; no longer in the Python: {stale}. "
            "Add the code to LEAN_NAMES and give it a gate in "
            "formal/lean/ClawBio/PrsGate/Gates.lean, or remove it from both."
        )
    cfg = gate.load_config()
    lines = [
        "-- Generated by formal/scripts/export_prs_applicability_gate.py from",
        "-- skills/prs-applicability-gate/prs_applicability_gate.py and its",
        "-- config/calibration.yaml. Do not edit.",
        "--",
        "-- The codes are REASON_CODES in its own order, which is the order the",
        "-- gate's documentation lists them in. The calibration parameters are",
        "-- Ints in fixed units; the model in Gates.lean abstracts each gate to",
        "-- the outcomes its comparisons can reach, so these are carried for the",
        "-- conformance test and for the record rather than compared here.",
        "",
        "namespace ClawBio.PrsGate",
        "",
        "/-- Every reason code the gate can emit (`REASON_CODES`). -/",
        "inductive Code where",
    ]
    lines += [f"  | {LEAN_NAMES[c]}" for c in codes]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "/-- The string the Python prints for each code. Used only by the JSON",
        "    emitter: Lean's String functions do not reduce in the kernel. -/",
        "def codeName : Code → String",
    ]
    lines += [f'  | Code.{LEAN_NAMES[c]} => "{c}"' for c in codes]
    lines += [
        "",
        "/-- A code's position in `REASON_CODES`, which is how",
        "    formal/prs-applicability-gate/expected.generated.json encodes it. -/",
        "def codeIndex : Code → Nat",
    ]
    lines += [f"  | Code.{LEAN_NAMES[c]} => {i}" for i, c in enumerate(codes)]
    lines += [
        "",
        f"/-- How many reason codes the gate defines: `len(REASON_CODES)`. -/",
        f"def codeCount : Nat := {len(codes)}",
        "",
        f'/-- `calibration_version`, for the record: "{cfg["calibration_version"]}". -/',
        f'def calibrationVersion : String := "{cfg["calibration_version"]}"',
        "",
    ]
    for name, (section, key), scale, doc in CONFIG_PARAMS:
        value = cfg[section][key]
        lines.append(f"/-- {doc} (`{section}.{key} = {value:g}`). -/")
        lines.append(f"def {name} : Int := {scaled(value, scale)}")
        lines.append("")
    lines.append("end ClawBio.PrsGate")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# The input space and the expected decision: a transcription of
# formal/lean/ClawBio/PrsGate/Gates.lean. Keep the two in step; Table.lean's
# --check mode enforces it.
# ---------------------------------------------------------------------------

PASS, FAIL, NA = "pass", "fail", "not_applicable"
SUPPORTED, RAW_ONLY, ABSTAIN = "SUPPORTED", "RAW_ONLY", "ABSTAIN"
SEVERITY = {SUPPORTED: 0, RAW_ONLY: 1, ABSTAIN: 2}

G2_VALUES = ["additive", "unsupported", "unreported", "unsupported_and_unreported"]
G3_VALUES = [True, False]
G4_VALUES = ["none_located", "reconcilable", "too_many_mismatches"]
G5_VALUES = ["unverified", "low_no_loss_reported", "low_with_variants_missing", "representative"]
#: `candidate.sex_specific` against `person.sex`, which G10 reads again: the
#: five reachable combinations. The last two have no `person.sex`.
SEX_VALUES = ["not_sex_specific_sex_known", "not_sex_specific_sex_unknown", "sex_matches",
              "sex_mismatch", "sex_not_provided"]
SEX_KNOWN = {"not_sex_specific_sex_known": True, "not_sex_specific_sex_unknown": False,
             "sex_matches": True, "sex_mismatch": True, "sex_not_provided": False}
G7_VALUES = ["resolved", "contradictory", "unavailable"]
EVAL_VALUES = ["no_relevant_evaluation", "not_informative", "informative_sex_covered",
               "informative_sex_unverified"]
#: Only reachable for a person whose sex is known: `gate_scores` needs a sex to
#: call an evaluation "the other sex".
EVAL_VALUES_SEX_KNOWN = EVAL_VALUES + ["informative_other_sex_only"]
REF_VALUES = ["unavailable", "robust", "sensitive", "sensitivity_unreported"]


def placements(sex_known: bool):
    """(placement, eval case, reference case); the unresolved placements read
    no evaluation or reference evidence at all."""
    return ([("not_claimed", None, None), ("claimed_but_short", None, None)]
            + [("resolved", ev, refd)
               for ev in (EVAL_VALUES_SEX_KNOWN if sex_known else EVAL_VALUES)
               for refd in REF_VALUES])


def _row(gate: str, outcome: str, effect: str, codes: list[str]) -> dict:
    return {"rule": gate, "outcome": outcome,
            "effect": effect if outcome == FAIL else None, "codes": codes}


def _na(gate: str) -> dict:
    return {"rule": gate, "outcome": NA, "effect": None, "codes": []}


def trace_for(g2: str, g3: bool, g4: str, g5: str, sex: str, g7: str,
              placement: str, ev: str | None, refd: str | None) -> list[dict]:
    rows = [_row("G1", PASS, ABSTAIN, [])]
    rows.append({
        "additive": _row("G2", PASS, ABSTAIN, []),
        "unsupported": _row("G2", FAIL, ABSTAIN, ["UNSUPPORTED_SCORE_FORMAT"]),
        "unreported": _row("G2", FAIL, ABSTAIN, ["SCORE_FORMAT_UNVERIFIED"]),
        "unsupported_and_unreported": _row(
            "G2", FAIL, ABSTAIN, ["UNSUPPORTED_SCORE_FORMAT", "SCORE_FORMAT_UNVERIFIED"]),
    }[g2])
    rows.append(_row("G3", PASS if g3 else FAIL, ABSTAIN, ["BUILD_UNRESOLVED"]))
    rows.append({
        "none_located": _na("G4"),
        "reconcilable": _row("G4", PASS, ABSTAIN, ["ALLELE_HARMONIZATION_FAILED"]),
        "too_many_mismatches": _row("G4", FAIL, ABSTAIN, ["ALLELE_HARMONIZATION_FAILED"]),
    }[g4])
    rows.append({
        "unverified": _row("G5", FAIL, ABSTAIN, ["SCOREABILITY_UNVERIFIED"]),
        "low_no_loss_reported": _row("G5", FAIL, ABSTAIN, ["LOW_SCOREABILITY"]),
        "low_with_variants_missing": _row(
            "G5", FAIL, ABSTAIN, ["LOW_SCOREABILITY", "VARIANTS_MISSING"]),
        "representative": _row("G5", PASS, ABSTAIN, ["LOW_SCOREABILITY"]),
    }[g5])
    rows.append({
        "not_sex_specific_sex_known": _na("G6"),
        "not_sex_specific_sex_unknown": _na("G6"),
        "sex_matches": _row("G6", PASS, ABSTAIN, []),
        "sex_mismatch": _row("G6", FAIL, ABSTAIN, ["SEX_POPULATION_MISMATCH"]),
        "sex_not_provided": _row("G6", FAIL, RAW_ONLY, ["SEX_NOT_PROVIDED"]),
    }[sex])
    rows.append({
        "resolved": _row("G7", PASS, RAW_ONLY, []),
        "contradictory": _row("G7", FAIL, RAW_ONLY, ["METADATA_CONTRADICTION"]),
        "unavailable": _row("G7", FAIL, RAW_ONLY, ["EVALUATION_METADATA_UNAVAILABLE"]),
    }[g7])
    resolved = placement == "resolved"
    rows.append(_row("G8", PASS if resolved else FAIL, RAW_ONLY, ["TARGET_REFERENCE_UNRESOLVED"]))
    if not resolved:
        rows += [_na("G9"), _na("G10"), _na("G11"), _na("G12")]
        return rows
    rows.append({
        "no_relevant_evaluation": _row("G9", FAIL, RAW_ONLY, ["NO_RELEVANT_EVALUATION"]),
        "not_informative": _row("G9", FAIL, RAW_ONLY, ["EVALUATION_NOT_INFORMATIVE"]),
    }.get(ev, _row("G9", PASS, RAW_ONLY, [])))
    rows.append({
        "informative_sex_covered": _row("G10", PASS, RAW_ONLY, []),
        "informative_other_sex_only": _row("G10", FAIL, RAW_ONLY, ["SEX_POPULATION_MISMATCH"]),
        "informative_sex_unverified": _row("G10", FAIL, RAW_ONLY, ["SEX_EVALUATION_UNVERIFIED"]),
    }.get(ev, _na("G10")))
    ref_ok = refd != "unavailable"
    rows.append(_row("G11", PASS if ref_ok else FAIL, RAW_ONLY,
                     ["REFERENCE_DISTRIBUTION_UNAVAILABLE"]))
    rows.append({
        "unavailable": _na("G12"),
        "robust": _row("G12", PASS, RAW_ONLY, []),
        "sensitive": _row("G12", FAIL, RAW_ONLY, ["REFERENCE_SENSITIVE"]),
        "sensitivity_unreported": _row("G12", FAIL, RAW_ONLY,
                                       ["REFERENCE_SENSITIVITY_UNVERIFIED"]),
    }[refd])
    return rows


def decision_for(*state) -> dict:
    rows = trace_for(*state)
    failed = [r for r in rows if r["outcome"] == FAIL]
    status = max((r["effect"] for r in failed), key=SEVERITY.get, default=SUPPORTED)
    primary = next((r for r in failed if r["effect"] == status), None)
    codes: list[str] = []
    for r in failed:
        for c in r["codes"]:
            if c not in codes:
                codes.append(c)
    return {
        "status": status,
        "primary_code": None if primary is None else primary["codes"][0],
        "primary_rule": None if primary is None else primary["rule"],
        "reason_codes": codes,
        "allowed": [status in (SUPPORTED, RAW_ONLY), status == SUPPORTED,
                    status == SUPPORTED, False],
        "outcomes": [r["outcome"] for r in rows],
        "effects": [r["effect"] for r in rows],
        "codes": [r["codes"] for r in rows],
    }


FIELDS = ["g2", "g3", "g4", "g5", "sex", "g7", "placement", "eval", "ref",
          "status", "primary_code", "primary_rule", "reason_codes", "allowed",
          "outcomes", "effects", "codes"]
#: 25,344 rows by twelve trace rows each, so the repeated parts are encoded:
#: outcomes and effects as one character per gate, and every reason code as its
#: index into the `codes` legend the file carries.
OUTCOME_CHAR = {PASS: "P", FAIL: "F", NA: "N"}
EFFECT_CHAR = {ABSTAIN: "A", RAW_ONLY: "R", None: "-"}


def space():
    for g2, g3, g4, g5, sex, g7 in itertools.product(
            G2_VALUES, G3_VALUES, G4_VALUES, G5_VALUES, SEX_VALUES, G7_VALUES):
        for pl in placements(SEX_KNOWN[sex]):
            yield (g2, g3, g4, g5, sex, g7, *pl)


def render_json() -> str:
    legend = list(_load().REASON_CODES)
    index = {code: i for i, code in enumerate(legend)}
    rows = []
    for state in space():
        d = decision_for(*state)
        rows.append([*state, d["status"],
                     None if d["primary_code"] is None else index[d["primary_code"]],
                     d["primary_rule"], [index[c] for c in d["reason_codes"]], d["allowed"],
                     "".join(OUTCOME_CHAR[o] for o in d["outcomes"]),
                     "".join(EFFECT_CHAR[e] for e in d["effects"]),
                     [[index[c] for c in cs] for cs in d["codes"]]])
    body = ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows)
    return ('{"fields":' + json.dumps(FIELDS, separators=(",", ":"))
            + ',\n"codes":' + json.dumps(legend, separators=(",", ":"))
            + ',\n"rows":[\n' + body + "]}\n")


# ---------------------------------------------------------------------------
# Non-vacuity counts, quoted in ClawBio/PrsGate/Rules.lean
# ---------------------------------------------------------------------------

def counts() -> dict[str, int]:
    rows = [(state, decision_for(*state)) for state in space()]

    def n(p) -> int:
        return sum(1 for state, d in rows if p(state, d))

    def failed_effects(d):
        return [e for o, e in zip(d["outcomes"], d["effects"]) if o == FAIL]

    return {
        "total": len(rows),
        "an ABSTAIN gate failed": n(lambda s, d: ABSTAIN in failed_effects(d)),
        "an ABSTAIN gate failed and a later gate passed":
            n(lambda s, d: any(e == ABSTAIN and PASS in d["outcomes"][i + 1:]
                               for i, e in enumerate(d["effects"]))),
        "an ABSTAIN gate failed and a RAW_ONLY gate failed too":
            n(lambda s, d: ABSTAIN in failed_effects(d) and RAW_ONLY in failed_effects(d)),
        "only RAW_ONLY gates failed":
            n(lambda s, d: failed_effects(d) and ABSTAIN not in failed_effects(d)),
        "nothing failed": n(lambda s, d: not failed_effects(d)),
        "percentile allowed": n(lambda s, d: d["allowed"][2]),
        "percentile withheld": n(lambda s, d: not d["allowed"][2]),
        "raw score allowed": n(lambda s, d: d["allowed"][0]),
        "at least one gate failed": n(lambda s, d: bool(failed_effects(d))),
        "at least two gates failed": n(lambda s, d: len(failed_effects(d)) >= 2),
        "a passing gate carries a code":
            n(lambda s, d: any(o == PASS and c for o, c in zip(d["outcomes"], d["codes"]))),
        "a passing gate carries a code that is not in reason_codes":
            n(lambda s, d: any(o == PASS and any(x not in d["reason_codes"] for x in c)
                               for o, c in zip(d["outcomes"], d["codes"]))),
        "placement resolved": n(lambda s, d: s[6] == "resolved"),
        "placement unresolved": n(lambda s, d: s[6] != "resolved"),
        "the person's sex is unknown": n(lambda s, d: not SEX_KNOWN[s[4]]),
        "G10 SEX_POPULATION_MISMATCH":
            n(lambda s, d: "SEX_POPULATION_MISMATCH" in d["codes"][9]),
        "G9 not_applicable": n(lambda s, d: d["outcomes"][8] == NA),
        "G10 not_applicable": n(lambda s, d: d["outcomes"][9] == NA),
        "G12 not_applicable": n(lambda s, d: d["outcomes"][11] == NA),
        "status SUPPORTED": n(lambda s, d: d["status"] == SUPPORTED),
        "status RAW_ONLY": n(lambda s, d: d["status"] == RAW_ONLY),
        "status ABSTAIN": n(lambda s, d: d["status"] == ABSTAIN),
    }


def main(argv: list[str]) -> int:
    if "--counts" in argv:
        for key, value in counts().items():
            print(f"{value:>6}  {key}")
        return 0
    lean, table = render_lean(), render_json()
    if "--check" in argv:
        stale = [str(p) for p, text in ((OUT_LEAN, lean), (OUT_JSON, table))
                 if not p.exists() or p.read_text(encoding="utf-8") != text]
        if stale:
            print("stale, regenerate with python formal/scripts/"
                  "export_prs_applicability_gate.py:\n  " + "\n  ".join(stale), file=sys.stderr)
            return 1
        print(f"{OUT_LEAN} and {OUT_JSON} are up to date")
        return 0
    OUT_LEAN.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_LEAN.write_text(lean, encoding="utf-8")
    OUT_JSON.write_text(table, encoding="utf-8")
    print(f"wrote {OUT_LEAN}\nwrote {OUT_JSON} ({sum(1 for _ in space())} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
