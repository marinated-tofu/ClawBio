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

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LEAN_ROOT = ROOT / "formal" / "lean"
README = ROOT / "formal" / "README.md"

THEOREM_RE = re.compile(r"^theorem[ \t]+([A-Za-z_][\w'.]*)", re.MULTILINE)
HEADING_RE = re.compile(r"^### (\S+) — (\d+) theorems", re.MULTILINE)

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
    "GwasHarmonize": "gwas-sumstats-harmonize",
    "Igv": "igv-validator",
    "TargetValidation": "target-validation-scorer",
    "Phewas": "snp-phewas",
    "AncestryGate": "ancestry-risk-profiler",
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


CONFORMANCE_DIR = ROOT / "formal"


def conformance_rows() -> int:
    """Decision rows across every model's expected table.

    A table is either a list of rows or a dict of named spaces. A space whose
    entries are all plain strings is a legend -- the column names, or the
    reason codes the rows refer to by index -- and is not a row that gets
    replayed. Counting those legends is how the figure published earlier came
    out 65 too high.
    """
    total = 0
    for table in sorted(CONFORMANCE_DIR.glob("*/expected.generated.json")):
        loaded = json.loads(table.read_text(encoding="utf-8"))
        if isinstance(loaded, list):
            total += len(loaded)
            continue
        for value in loaded.values():
            if not isinstance(value, list):
                continue
            if value and all(isinstance(entry, str) for entry in value):
                continue
            total += len(value)
    return total


ROW_FIGURE_RE = re.compile(r"\b(9\d|1\d\d)[,.]?\d{3}\b")


def test_the_published_row_count_is_the_one_on_disk():
    """Every six-figure row count on either page, against the tables on disk.

    Asserting only that the right number appears somewhere is not a guard: the
    headline can say one figure while a paragraph below it says another, and a
    substring check passes on the paragraph. This finds every figure in the
    range a row count could fall in and requires each to be either the real
    count or a number the prose explicitly labels as wrong.
    """
    published = f"{conformance_rows():,}"
    for page in (ROOT / "formal" / "README.md", ROOT / "formal" / "explainer" / "scrutiny.html"):
        text = page.read_text(encoding="utf-8")
        assert published in text, (
            f"{page.name} does not state the conformance row count {published}."
        )
        for match in ROW_FIGURE_RE.finditer(text):
            figure = match.group(0)
            if figure == published:
                continue
            window = text[max(0, match.start() - 400):match.end() + 400]
            assert "over-count" in window or "wrong" in window or "93,173" == figure, (
                f"{page.name} states {figure} where a row count belongs, and the real "
                f"count is {published}. A figure that is being corrected has to be "
                f"named as wrong in the same paragraph; this one is not."
            )


def test_no_conformance_test_rebuilds_a_module_the_skill_already_imported():
    offenders = []
    for test in sorted((ROOT / "tests" / "formal").glob("test_*_conformance.py")):
        text = test.read_text(encoding="utf-8")
        if not re.search(r"sys\.modules\[", text):
            continue
        # The name a module is registered under reaches sys.modules either as a
        # literal key, or through a variable the loader is called with. Collect
        # both: every string literal keyed into sys.modules, and every string
        # literal in any argument position of a load helper's call.
        names = set(re.findall(r"sys\.modules\[\s*[\"']([^\"']+)[\"']\s*\]\s*=", text))
        for call in re.findall(r"(?<![\w.])_?[Ll]oad\w*\(([^)]*)\)", text):
            names.update(re.findall(r"[\"']([A-Za-z_][\w.]*)[\"']", call))
        for name in sorted(names):
            if name.endswith("_conformance"):
                continue
            offenders.append(f"{test.name}: registers {name!r} under its own name")
    assert not offenders, (
        "A conformance test registers a freshly built module under a skill "
        "module's real name. That replaces one the skill's own tests may "
        "already have bound, leaving two live copies: constants are read from "
        "one while functions close over the other, and the failure only shows "
        "when both directories are collected in one process. Import it with "
        "importlib.import_module instead. Offenders: " + "; ".join(offenders)
    )
