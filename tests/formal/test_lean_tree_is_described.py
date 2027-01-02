"""Check that formal/README.md and ClawBio.lean describe the Lean tree on disk.

Two kinds of drift this catches, both found by an audit of the first eight
models rather than by anything in the repository:

* A module on disk that `ClawBio.lean` does not import is never built by
  `lake build` and never seen by `formal/scripts/audit_axioms.lean`. The
  axiom audit is the guarantee that no theorem rests on `sorry` or a private
  axiom, and its coverage is exactly the import closure, so a module outside
  that closure is unproved while appearing to be proved.
* A theorem count in the README that no longer matches the source. The
  README is how anyone who will not read 7,000 lines of Lean forms a view of
  what is proved, so a wrong count there is a wrong claim.

Needs no Lean: both checks read the sources.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LEAN_ROOT = ROOT / "formal" / "lean"
README = ROOT / "formal" / "README.md"

#: `theorem foo` at the start of a line, so prose saying "theorem" does not
#: count. A `private theorem` is a helper lemma, not a claim about the skill,
#: so it is not counted either.
THEOREM_RE = re.compile(r"^theorem[ \t]+([A-Za-z_][\w'.]*)", re.MULTILINE)
#: "### sample-qc-triage — 32 theorems, 31,104 inputs"
HEADING_RE = re.compile(r"^### (\S+) — (\d+) theorems", re.MULTILINE)

#: The README heading name for each directory under ClawBio/. A new model is
#: added here, so that forgetting its README section fails rather than passing.
SKILL_OF_MODULE = {
    "Pharmgx": "pharmgx-reporter",
    "Cnv": "cnv-acmg-classifier",
    "Marker": "marker-dominance-mapper",
    "Prs": "gwas-prs",
    "Nutrigx": "nutrigx",
    "Crispr": "crispr-screen-triage",
    "Equity": "equity-scorer",
    "SampleQc": "sample-qc-triage",
    "PrsGate": "prs-applicability-gate",
    "PrsAbstain": "prs-abstain",
    "Acmg": "clinical-variant-reporter",
    "VariantAnn": "variant-annotation",
    "Methylation": "claw-methylation-cycle",
    "VariantPrioritizer": "clinical-variant-prioritizer",
    "GenomeCompare": "genome-compare",
    "RareHighImpact": "rare-high-impact-variants",
}


def module_name(path: Path) -> str:
    return ".".join(path.relative_to(LEAN_ROOT).with_suffix("").parts)


def imported_modules() -> set[str]:
    """Every module reachable from ClawBio.lean, following imports."""
    seen: set[str] = set()
    queue = ["ClawBio"]
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        source = LEAN_ROOT / Path(*name.split(".")).with_suffix(".lean")
        if not source.exists():
            continue
        for line in source.read_text(encoding="utf-8").splitlines():
            if line.startswith("import "):
                queue.append(line.removeprefix("import ").strip())
    return seen


def test_every_model_has_a_readme_section():
    """A directory under ClawBio/ with no entry in the map above is a model
    nobody wrote a README section for."""
    dirs = {p.name for p in (LEAN_ROOT / "ClawBio").iterdir() if p.is_dir()}
    assert dirs == set(SKILL_OF_MODULE), (
        f"on disk but undescribed: {sorted(dirs - set(SKILL_OF_MODULE))}; "
        f"described but absent: {sorted(set(SKILL_OF_MODULE) - dirs)}"
    )


def test_every_lean_module_is_built_and_audited():
    """A module outside ClawBio.lean's import closure is never checked."""
    on_disk = {module_name(p) for p in LEAN_ROOT.rglob("ClawBio/**/*.lean")}
    on_disk.add("ClawBio")
    orphans = sorted(on_disk - imported_modules())
    assert not orphans, (
        "These modules are on disk but outside ClawBio.lean's import closure, "
        "so lake build never compiles them and audit_axioms.lean never sees "
        f"them: {orphans}. Add each to formal/lean/ClawBio.lean."
    )


@pytest.mark.parametrize("directory", sorted(SKILL_OF_MODULE))
def test_the_readme_theorem_count_matches_the_source(directory: str):
    counts = dict(
        (skill, int(n)) for skill, n in HEADING_RE.findall(README.read_text(encoding="utf-8"))
    )
    skill = SKILL_OF_MODULE[directory]
    assert skill in counts, f"formal/README.md has no '### {skill} — N theorems' heading"
    actual = sum(
        len(THEOREM_RE.findall(p.read_text(encoding="utf-8")))
        for p in sorted((LEAN_ROOT / "ClawBio" / directory).glob("*.lean"))
    )
    assert counts[skill] == actual, (
        f"formal/README.md says {skill} has {counts[skill]} theorems; "
        f"ClawBio/{directory}/ holds {actual}"
    )
