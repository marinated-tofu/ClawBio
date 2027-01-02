"""Export target-validation-scorer's scoring constants to Lean, and its space to JSON.

Two products, both derived from the shipped code rather than retyped:

* `formal/lean/ClawBio/TargetValidation/Constants.lean` — every threshold and
  every point value of the five dimension scorers, the two confidence cutoffs,
  the four decision tiers and the per-dimension maximum. The step thresholds and
  the points they award are found by *running* the shipped scorers over a grid
  and reading off where each answer changes, so a threshold moved in the skill
  moves the proofs with it. The two confidence cutoffs (`s >= 14`, `s >= 8`) are
  not reachable by any achievable score — druggability tops out at 16 and
  chemical matter at 15, and neither can make 14 — so they are read from the
  shipped source's AST instead, and the script checks that the same two
  constants govern both dimensions.

* `formal/target-validation-scorer/expected.generated.json` — every input of the
  three modelled spaces with the decision expected for it. The expectations are a
  restatement of the scoring rules written against the exported constants,
  independent of both the skill's functions and the Lean model, so that
  `tests/formal/test_target_validation_scorer_conformance.py` replaying them
  through the real `validate_target` compares two encodings rather than the code
  with itself, and `formal/scripts/target_validation_scorer_table.lean --check`
  ties the same file to the model.

Numbers in the JSON are whole numbers of a fixed unit, never floats: an
association score is in thousandths, a clinical phase in tenths, a resolution in
hundredths of an angstrom. The conformance test converts each to the exact
decimal it stands for before handing it to the Python.

Usage: python formal/scripts/export_target_validation_scorer.py [--check]
"""

from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = (
    ROOT / "skills" / "target-validation-scorer" / "target_validation_scorer.py"
)
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "TargetValidation" / "Constants.lean"
JSON_OUT = ROOT / "formal" / "target-validation-scorer" / "expected.generated.json"

TRACTABLE = ("kinase", "gpcr", "nuclear receptor", "protease", "ion channel")


def load_module():
    spec = importlib.util.spec_from_file_location("target_validation_scorer", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module




def _steps(values: list[int], award) -> list[tuple[int, int]]:
    """[(threshold, points)] for a step function, highest step first.

    `values` is an ascending grid of the field in its fixed unit and `award` maps
    one grid value to the points the shipped scorer gives it. A step is recorded
    at the first grid value whose award differs from the one below it.
    """
    out: list[tuple[int, int]] = []
    previous = award(values[0])
    for v in values[1:]:
        now = award(v)
        if now != previous:
            out.append((v, now))
            previous = now
    out.reverse()
    return out


def _ast_confidence_cutoffs(function: str) -> tuple[int, int]:
    """The two `s >= N` cutoffs of one scorer, in source order (high, medium)."""
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function:
            found = [
                cmp.comparators[0].value
                for cmp in ast.walk(node)
                if isinstance(cmp, ast.Compare)
                and isinstance(cmp.ops[0], ast.GtE)
                and isinstance(cmp.left, ast.Name)
                and cmp.left.id == "s"
                and isinstance(cmp.comparators[0], ast.Constant)
            ]
            if len(found) != 2:
                raise SystemExit(
                    f"{function} no longer has exactly two `s >= N` confidence "
                    f"cutoffs; found {found}"
                )
            return found[0], found[1]
    raise SystemExit(f"{function} is not in {MODULE_PATH}")


def derive(m) -> dict:
    d: dict[str, int] = {}
    d["dimension_max"] = int(m.DIMENSION_MAX)
    d["dimension_count"] = len(m.DIMENSIONS)

    disease = _steps(
        list(range(0, 1001)),
        lambda k: m.score_disease_association({"overall_score": k / 1000})["score"],
    )
    if len(disease) != 2:
        raise SystemExit(f"score_disease_association has {len(disease)} steps, expected 2")
    (d["disease_high_at"], d["disease_high_points"]) = disease[0]
    (d["disease_mid_at"], d["disease_mid_points"]) = disease[1]

    base = m.score_druggability({"target_class": "", "known_ligands": 0})["score"]
    if base != 0:
        raise SystemExit(f"an unclassed target with no ligands scores {base}, expected 0")
    tract = {
        m.score_druggability({"target_class": c, "known_ligands": 0})["score"]
        for c in TRACTABLE
    }
    if len(tract) != 1:
        raise SystemExit(f"the tractable classes no longer score alike: {sorted(tract)}")
    d["class_tractable_points"] = tract.pop()
    d["class_other_points"] = m.score_druggability(
        {"target_class": "unclassified family", "known_ligands": 0}
    )["score"]
    ligands = _steps(
        list(range(0, 601)),
        lambda n: m.score_druggability({"target_class": "", "known_ligands": n})["score"],
    )
    if len(ligands) != 4:
        raise SystemExit(f"known_ligands has {len(ligands)} steps, expected 4")
    for i, (at, points) in enumerate(ligands):
        d[f"ligand_t{3 - i}_at"], d[f"ligand_t{3 - i}_points"] = at, points

    compounds = _steps(
        list(range(0, 601)),
        lambda n: m.score_chemical_matter(
            {"bioactive_compounds": n, "compounds_sub_100nM": 0}
        )["score"],
    )
    if len(compounds) != 4:
        raise SystemExit(f"bioactive_compounds has {len(compounds)} steps, expected 4")
    for i, (at, points) in enumerate(compounds):
        d[f"compound_t{3 - i}_at"], d[f"compound_t{3 - i}_points"] = at, points
    potent = _steps(
        list(range(0, 101)),
        lambda n: m.score_chemical_matter(
            {"bioactive_compounds": 0, "compounds_sub_100nM": n}
        )["score"],
    )
    if len(potent) != 3:
        raise SystemExit(f"compounds_sub_100nM has {len(potent)} steps, expected 3")
    for i, (at, points) in enumerate(potent):
        d[f"potent_t{2 - i}_at"], d[f"potent_t{2 - i}_points"] = at, points

    phase = _steps(
        list(range(0, 41)),
        lambda k: m.score_clinical_precedent(
            {"max_phase": k / 10, "trials_completed": 0, "trials_active": 0}
        )["score"],
    )
    if len(phase) != 1:
        raise SystemExit(f"max_phase has {len(phase)} score steps, expected 1")
    d["clin_phase_at"], d["clin_phase_points"] = phase[0]
    d["clin_trials_points"] = m.score_clinical_precedent(
        {"max_phase": 0, "trials_completed": 1, "trials_active": 0}
    )["score"]
    if d["clin_trials_points"] != m.score_clinical_precedent(
        {"max_phase": 0, "trials_completed": 0, "trials_active": 1}
    )["score"]:
        raise SystemExit("an active trial and a completed trial no longer score alike")
    phase_conf = _steps(
        list(range(0, 41)),
        lambda k: {"low": 0, "medium": 1, "high": 2}[
            m.score_clinical_precedent(
                {"max_phase": k / 10, "trials_completed": 0, "trials_active": 0}
            )["confidence"]
        ],
    )
    if len(phase_conf) != 2:
        raise SystemExit(f"max_phase has {len(phase_conf)} confidence steps, expected 2")
    d["clin_conf_high_at"] = phase_conf[0][0]
    d["clin_conf_medium_at"] = phase_conf[1][0]

    resolution = _steps(
        list(range(0, 501)),
        lambda r: m.score_structural_data(
            {"pdb_structures": 1, "co_crystal_ligands": True, "best_resolution_A": r / 100}
        )["score"],
    )
    if len(resolution) != 1:
        raise SystemExit(
            f"best_resolution_A has {len(resolution)} steps, expected 1 "
            f"(a 0.0 A resolution read as absent would give two)"
        )
    at, points = resolution[0]
    d["resolution_below"] = at
    d["struct_full_points"] = m.score_structural_data(
        {"pdb_structures": 1, "co_crystal_ligands": True, "best_resolution_A": 0.0}
    )["score"]
    d["struct_partial_points"] = points
    if d["struct_partial_points"] != m.score_structural_data(
        {"pdb_structures": 0, "alphafold_available": True}
    )["score"]:
        raise SystemExit("an AlphaFold model and a ligand-free PDB no longer score alike")
    d["resolution_default"] = 9900
    if m.score_structural_data(
        {"pdb_structures": 1, "co_crystal_ligands": True}
    )["score"] != d["struct_partial_points"]:
        raise SystemExit("an absent resolution is being read as a good one")

    high, medium = _ast_confidence_cutoffs("score_druggability")
    if (high, medium) != _ast_confidence_cutoffs("score_chemical_matter"):
        raise SystemExit(
            "score_druggability and score_chemical_matter no longer share their "
            "confidence cutoffs; the Lean model states one pair for both"
        )
    d["conf_high_at"], d["conf_medium_at"] = high, medium

    tiers = list(m.DECISION_TIERS)
    if [name for _, name, _ in tiers] != ["GO", "CONDITIONAL_GO", "REVIEW", "NO_GO"]:
        raise SystemExit(f"the decision tiers are no longer the four modelled: {tiers}")
    d["tier_go_at"] = tiers[0][0]
    d["tier_conditional_at"] = tiers[1][0]
    d["tier_review_at"] = tiers[2][0]
    if not (d["tier_go_at"] > d["tier_conditional_at"] > d["tier_review_at"] > tiers[3][0]):
        raise SystemExit(f"the decision tiers are not descending: {tiers}")

    if m.NO_DECISION != "INSUFFICIENT_EVIDENCE":
        raise SystemExit(f"the withheld-tier name moved to {m.NO_DECISION!r}")
    return d



LEAN_FIELDS: list[tuple[str, str, str]] = [
    ("dimensionMax", "dimension_max", "`DIMENSION_MAX`: the points one dimension can carry."),
    ("dimensionCount", "dimension_count", "`len(DIMENSIONS)`: the dimensions a full tier needs."),
    ("diseaseHighAt", "disease_high_at",
     "`overall_score` in thousandths at or above which disease association is full."),
    ("diseaseHighPoints", "disease_high_points", "The points it awards there."),
    ("diseaseMidAt", "disease_mid_at", "The middle `overall_score` step, in thousandths."),
    ("diseaseMidPoints", "disease_mid_points", "The points it awards there."),
    ("classTractablePoints", "class_tractable_points",
     "Points for a historically tractable target class."),
    ("classOtherPoints", "class_other_points", "Points for any other named class."),
    ("ligandT3At", "ligand_t3_at", "`known_ligands` strictly above which the top step applies."),
    ("ligandT3Points", "ligand_t3_points", ""),
    ("ligandT2At", "ligand_t2_at", ""),
    ("ligandT2Points", "ligand_t2_points", ""),
    ("ligandT1At", "ligand_t1_at", ""),
    ("ligandT1Points", "ligand_t1_points", ""),
    ("ligandT0At", "ligand_t0_at", ""),
    ("ligandT0Points", "ligand_t0_points", ""),
    ("compoundT3At", "compound_t3_at", "`bioactive_compounds` steps, strict."),
    ("compoundT3Points", "compound_t3_points", ""),
    ("compoundT2At", "compound_t2_at", ""),
    ("compoundT2Points", "compound_t2_points", ""),
    ("compoundT1At", "compound_t1_at", ""),
    ("compoundT1Points", "compound_t1_points", ""),
    ("compoundT0At", "compound_t0_at", ""),
    ("compoundT0Points", "compound_t0_points", ""),
    ("potentT2At", "potent_t2_at", "`compounds_sub_100nM` steps, strict."),
    ("potentT2Points", "potent_t2_points", ""),
    ("potentT1At", "potent_t1_at", ""),
    ("potentT1Points", "potent_t1_points", ""),
    ("potentT0At", "potent_t0_at", ""),
    ("potentT0Points", "potent_t0_points", ""),
    ("clinPhaseAt", "clin_phase_at",
     "`max_phase` in tenths at or above which clinical precedent is full."),
    ("clinPhasePoints", "clin_phase_points", ""),
    ("clinTrialsPoints", "clin_trials_points",
     "Points for a completed or active trial with no phase on record."),
    ("clinConfHighAt", "clin_conf_high_at", "`max_phase` in tenths for high confidence."),
    ("clinConfMediumAt", "clin_conf_medium_at", "`max_phase` in tenths for medium confidence."),
    ("resolutionBelow", "resolution_below",
     "Resolution in hundredths of an angstrom strictly below which a structure is usable."),
    ("resolutionDefault", "resolution_default",
     "The resolution `_number` substitutes when no key carried one, in hundredths."),
    ("structFullPoints", "struct_full_points", ""),
    ("structPartialPoints", "struct_partial_points", ""),
    ("confHighAt", "conf_high_at", "Sub-score at or above which druggability or chemical "
     "matter is high confidence."),
    ("confMediumAt", "conf_medium_at", ""),
    ("tierGoAt", "tier_go_at", "Adjusted score at or above which the tier is GO."),
    ("tierConditionalAt", "tier_conditional_at", ""),
    ("tierReviewAt", "tier_review_at", ""),
]


def render_lean(m) -> str:
    d = derive(m)
    lines = [
        "-- Generated by formal/scripts/export_target_validation_scorer.py from",
        "-- skills/target-validation-scorer/target_validation_scorer.py. Do not edit.",
        "--",
        "-- Every step threshold and every point value below was found by RUNNING the",
        "-- shipped scorers over a grid of the field in its fixed unit and reading off",
        "-- where the answer changes. The two confidence cutoffs are read from the",
        "-- source's AST, because no achievable sub-score sits on either of them.",
        "",
        "namespace ClawBio.TargetValidation",
        "",
    ]
    for lean_name, key, doc in LEAN_FIELDS:
        if doc:
            lines.append(f"/-- {doc} -/")
        lines.append(f"def {lean_name} : Int := {d[key]}")
        lines.append("")
    lines += ["end ClawBio.TargetValidation", ""]
    return "\n".join(lines)



CLASSES = ("absent", "other", "tractable")
ASSOC_GRID: list[int | None] = [None, 0, 399, 400, 401, 699, 700, 701, 1000]
LIGAND_GRID: list[int | None] = [None, 0, 1, 10, 11, 100, 101, 500, 501]
COMPOUND_GRID: list[int | None] = [None, 0, 1, 10, 11, 100, 101, 500, 501]
POTENT_GRID: list[int | None] = [None, 0, 1, 10, 11, 50, 51]
PHASE_GRID: list[int | None] = [None, 0, 5, 9, 10, 11, 20]
TRIAL_GRID: list[int | None] = [None, 0, 1]
PDB_GRID: list[int | None] = [None, 0, 1]
RESOLUTION_GRID: list[int | None] = [None, 0, 1, 249, 250, 251, 9900]

PENALTY_GRID: list[list[int]] = [[], [0], [-10], [-17, 0], [-100], [25], [-5, 3]]


def disease_grid() -> list[dict | None]:
    return [None] + [{"overall_score_thousandths": a} for a in ASSOC_GRID]


def drug_grid() -> list[dict | None]:
    return [None] + [
        {"target_class": c, "known_ligands": n} for c in CLASSES for n in LIGAND_GRID
    ]


def chem_grid() -> list[dict | None]:
    return [None] + [
        {"bioactive_compounds": c, "compounds_sub_100nM": p}
        for c in COMPOUND_GRID
        for p in POTENT_GRID
    ]


def clin_grid() -> list[dict | None]:
    return [None] + [
        {"max_phase_tenths": ph, "trials_completed": c, "trials_active": a}
        for ph in PHASE_GRID
        for c in TRIAL_GRID
        for a in TRIAL_GRID
    ]


def struct_grid() -> list[dict | None]:
    return [None] + [
        {
            "pdb_structures": p,
            "best_resolution_centi_angstrom": r,
            "co_crystal_ligands": cc,
            "alphafold_available": af,
        }
        for p in PDB_GRID
        for r in RESOLUTION_GRID
        for cc in (False, True)
        for af in (False, True)
    ]


GRIDS = {
    "disease_association": disease_grid,
    "druggability": drug_grid,
    "chemical_matter": chem_grid,
    "clinical_precedent": clin_grid,
    "structural_data": struct_grid,
}


def _step(value: int, steps: list[tuple[int, int]]) -> int:
    """The points a step function awards, highest step first.

    `derive` records each threshold as the first grid value whose award differs
    from the one below it, so the comparison here is `>=`: `known_ligands > 500`
    in the shipped code is recorded as 501 and tested as `>= 501`.
    """
    for at, points in steps:
        if value >= at:
            return points
    return 0


def expected_sub(d: dict, dimension: str, ev: dict | None) -> dict:
    """The sub-score the skill reports for one dimension. A restatement."""
    low = {"score": None, "confidence": "low", "unmeasured": None}
    if ev is None:
        return low
    cap = d["dimension_max"]

    def missing(field: str) -> dict:
        return {"score": None, "confidence": "low", "unmeasured": field}

    if dimension == "disease_association":
        raw = ev["overall_score_thousandths"]
        if raw is None:
            return missing("overall_score")
        if raw >= d["disease_high_at"]:
            s = d["disease_high_points"]
        elif raw >= d["disease_mid_at"]:
            s = d["disease_mid_points"]
        else:
            s = 0
        conf = ("high" if s == d["disease_high_points"]
                else "medium" if s == d["disease_mid_points"] else "low")
        return {"score": s, "confidence": conf, "unmeasured": None}

    if dimension == "druggability":
        n = ev["known_ligands"]
        if n is None:
            return missing("known_ligands")
        cls = {"absent": 0, "other": d["class_other_points"],
               "tractable": d["class_tractable_points"]}[ev["target_class"]]
        steps = [(d[f"ligand_t{i}_at"], d[f"ligand_t{i}_points"]) for i in (3, 2, 1, 0)]
        s = min(cap, cls + _step(n, steps))
        return {"score": s, "confidence": _conf(d, s), "unmeasured": None}

    if dimension == "chemical_matter":
        c = ev["bioactive_compounds"]
        if c is None:
            return missing("bioactive_compounds")
        p = ev["compounds_sub_100nM"]
        if p is None:
            return missing("compounds_sub_100nM")
        csteps = [(d[f"compound_t{i}_at"], d[f"compound_t{i}_points"]) for i in (3, 2, 1, 0)]
        psteps = [(d[f"potent_t{i}_at"], d[f"potent_t{i}_points"]) for i in (2, 1, 0)]
        s = min(cap, _step(c, csteps) + _step(p, psteps))
        return {"score": s, "confidence": _conf(d, s), "unmeasured": None}

    if dimension == "clinical_precedent":
        ph = ev["max_phase_tenths"]
        if ph is None:
            return missing("max_phase")
        c, a = ev["trials_completed"], ev["trials_active"]
        if c is None:
            return missing("trials_completed")
        if a is None:
            return missing("trials_active")
        if ph >= d["clin_phase_at"]:
            s = d["clin_phase_points"]
        elif c > 0 or a > 0:
            s = d["clin_trials_points"]
        else:
            s = 0
        conf = ("high" if ph >= d["clin_conf_high_at"]
                else "medium" if ph >= d["clin_conf_medium_at"] else "low")
        return {"score": s, "confidence": conf, "unmeasured": None}

    p = ev["pdb_structures"]
    if p is None:
        return missing("pdb_structures")
    r = ev["best_resolution_centi_angstrom"]
    if r is None:
        return missing("best_resolution_A")
    if p > 0 and ev["co_crystal_ligands"] and r < d["resolution_below"]:
        s = d["struct_full_points"]
    elif p > 0 or ev["alphafold_available"]:
        s = d["struct_partial_points"]
    else:
        s = 0
    conf = ("high" if s == d["struct_full_points"]
            else "medium" if s == d["struct_partial_points"] else "low")
    return {"score": s, "confidence": conf, "unmeasured": None}


def _conf(d: dict, s: int) -> str:
    if s >= d["conf_high_at"]:
        return "high"
    return "medium" if s >= d["conf_medium_at"] else "low"


DIMENSION_ORDER = ("disease_association", "druggability", "chemical_matter",
                   "clinical_precedent", "structural_data")


def expected_target(d: dict, profile: dict, penalties: list[int]) -> dict | None:
    """The whole decision, or None when the input is refused. A restatement."""
    if any(p > 0 for p in penalties):
        return None
    subs = [expected_sub(d, dim, profile[dim]) for dim in DIMENSION_ORDER]
    raw = sum(s["score"] for s in subs if s["score"] is not None)
    penalty = sum(penalties)
    adjusted = max(0, raw + penalty)
    scored = sum(1 for s in subs if s["score"] is not None)
    if scored < d["dimension_count"]:
        decision = "INSUFFICIENT_EVIDENCE"
    elif adjusted >= d["tier_go_at"]:
        decision = "GO"
    elif adjusted >= d["tier_conditional_at"]:
        decision = "CONDITIONAL_GO"
    elif adjusted >= d["tier_review_at"]:
        decision = "REVIEW"
    else:
        decision = "NO_GO"
    return {"raw": raw, "penalty": penalty, "adjusted": adjusted,
            "dimensions_scored": scored,
            "score_denominator": scored * d["dimension_max"], "decision": decision}


LEVELS: dict[str, list[dict | None]] = {
    "disease_association": [
        None,
        {"overall_score_thousandths": None},
        {"overall_score_thousandths": 0},
        {"overall_score_thousandths": 400},
        {"overall_score_thousandths": 700},
    ],
    "druggability": [
        None,
        {"target_class": "tractable", "known_ligands": None},
        {"target_class": "absent", "known_ligands": 0},
        {"target_class": "other", "known_ligands": 11},
        {"target_class": "tractable", "known_ligands": 501},
    ],
    "chemical_matter": [
        None,
        {"bioactive_compounds": None, "compounds_sub_100nM": 0},
        {"bioactive_compounds": 0, "compounds_sub_100nM": 0},
        {"bioactive_compounds": 11, "compounds_sub_100nM": 11},
        {"bioactive_compounds": 501, "compounds_sub_100nM": 51},
    ],
    "clinical_precedent": [
        None,
        {"max_phase_tenths": None, "trials_completed": 0, "trials_active": 0},
        {"max_phase_tenths": 0, "trials_completed": 0, "trials_active": 0},
        {"max_phase_tenths": 0, "trials_completed": 1, "trials_active": 0},
        {"max_phase_tenths": 30, "trials_completed": 1, "trials_active": 1},
    ],
    "structural_data": [
        None,
        {"pdb_structures": None, "best_resolution_centi_angstrom": 180,
         "co_crystal_ligands": True, "alphafold_available": True},
        {"pdb_structures": 0, "best_resolution_centi_angstrom": 9900,
         "co_crystal_ligands": False, "alphafold_available": False},
        {"pdb_structures": 1, "best_resolution_centi_angstrom": 9900,
         "co_crystal_ligands": False, "alphafold_available": False},
        {"pdb_structures": 1, "best_resolution_centi_angstrom": 100,
         "co_crystal_ligands": True, "alphafold_available": True},
    ],
}


def profiles() -> list[dict]:
    out = []
    for a in LEVELS["disease_association"]:
        for b in LEVELS["druggability"]:
            for c in LEVELS["chemical_matter"]:
                for e in LEVELS["clinical_precedent"]:
                    for f in LEVELS["structural_data"]:
                        out.append(dict(zip(DIMENSION_ORDER, (a, b, c, e, f))))
    return out


def penalty_profiles() -> list[dict]:
    full = {dim: LEVELS[dim][4] for dim in DIMENSION_ORDER}
    mid = {dim: LEVELS[dim][3] for dim in DIMENSION_ORDER}
    one = {dim: (LEVELS[dim][4] if dim == "disease_association" else None)
           for dim in DIMENSION_ORDER}
    return [full, mid, one]




def _row(fields: list[tuple[str, str]]) -> str:
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def _bool(value: bool) -> str:
    return "true" if value else "false"


def _ev_json(dimension: str, ev: dict | None) -> str:
    if ev is None:
        return "null"
    if dimension == "disease_association":
        return _row([("overall_score_thousandths", _num(ev["overall_score_thousandths"]))])
    if dimension == "druggability":
        return _row([("target_class", '"' + ev["target_class"] + '"'),
                     ("known_ligands", _num(ev["known_ligands"]))])
    if dimension == "chemical_matter":
        return _row([("bioactive_compounds", _num(ev["bioactive_compounds"])),
                     ("compounds_sub_100nM", _num(ev["compounds_sub_100nM"]))])
    if dimension == "clinical_precedent":
        return _row([("max_phase_tenths", _num(ev["max_phase_tenths"])),
                     ("trials_completed", _num(ev["trials_completed"])),
                     ("trials_active", _num(ev["trials_active"]))])
    return _row([("pdb_structures", _num(ev["pdb_structures"])),
                 ("best_resolution_centi_angstrom",
                  _num(ev["best_resolution_centi_angstrom"])),
                 ("co_crystal_ligands", _bool(ev["co_crystal_ligands"])),
                 ("alphafold_available", _bool(ev["alphafold_available"]))])


def _profile_json(profile: dict) -> str:
    return _row([(dim, _ev_json(dim, profile[dim])) for dim in DIMENSION_ORDER])


def _target_row(d: dict, profile: dict, penalties: list[int]) -> str:
    want = expected_target(d, profile, penalties)
    keys = ("raw", "penalty", "adjusted", "dimensions_scored", "score_denominator")
    fields = [("space", '"target"'),
              ("evidence", _profile_json(profile)),
              ("safety_penalties", "[" + ",".join(str(p) for p in penalties) + "]"),
              ("outcome", '"input_error"' if want is None else '"decided"')]
    fields += [(k, _num(None if want is None else want[k])) for k in keys]
    fields.append(("decision", "null" if want is None else '"' + want["decision"] + '"'))
    return _row(fields)


def json_rows(m) -> list[str]:
    d = derive(m)
    rows: list[str] = []
    for dimension in DIMENSION_ORDER:
        for ev in GRIDS[dimension]():
            want = expected_sub(d, dimension, ev)
            rows.append(_row([
                ("space", '"dimension"'),
                ("dimension", '"' + dimension + '"'),
                ("evidence", _ev_json(dimension, ev)),
                ("score", _num(want["score"])),
                ("confidence", '"' + want["confidence"] + '"'),
                ("unmeasured",
                 "null" if want["unmeasured"] is None else '"' + want["unmeasured"] + '"'),
            ]))
    for profile in profiles():
        rows.append(_target_row(d, profile, []))
    for profile in penalty_profiles():
        for penalties in PENALTY_GRID:
            rows.append(_target_row(d, profile, penalties))
    return rows


def render_json(m) -> str:
    return "[" + ",\n".join(json_rows(m)) + "]\n"


def main() -> None:
    module = load_module()
    products = [(LEAN_OUT, render_lean(module)), (JSON_OUT, render_json(module))]
    if "--check" in sys.argv:
        stale = [
            str(path)
            for path, text in products
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit(
                "stale, run python formal/scripts/export_target_validation_scorer.py: "
                + ", ".join(stale)
            )
        for path, _ in products:
            print(f"{path} is up to date")
        return
    for path, text in products:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
