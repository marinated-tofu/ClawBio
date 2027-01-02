"""Check `formal/coverage.generated.json` against the repository.

"Every skill in the library was looked at" is the kind of claim that is true
when it is written and quietly false a month later. This checks it: every skill
appears exactly once, no skill is missing, no skill is unclassified, and a
skill recorded as proved or ledgered has the files that state implies.

Needs no Lean: the Lean side is checked by looking for the model directory.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_lean_tree_is_described import LEAN_ROOT, SKILL_OF_MODULE  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
COVERAGE = ROOT / "formal" / "coverage.generated.json"
TRIAGE = ROOT / "formal" / "audits" / "what-is-worth-proving.md"
STATES = {"proved", "ledgered", "audited", "thin", "no-logic", "planned", "unclassified"}


def entries() -> list[dict[str, str]]:
    return json.loads(COVERAGE.read_text(encoding="utf-8"))


def skills() -> set[str]:
    return {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}


def test_every_skill_appears_exactly_once():
    names = [e["skill"] for e in entries()]
    assert len(names) == len(set(names)), "a skill is listed twice"
    assert set(names) == skills(), (
        f"missing from the file: {sorted(skills() - set(names))}; "
        f"in the file but not in skills/: {sorted(set(names) - skills())}"
    )


def test_no_skill_is_unclassified():
    """A skill no sweep reached is the thing this file exists to surface."""
    stray = [e["skill"] for e in entries() if e["state"] == "unclassified"]
    assert not stray, (
        f"no sweep reached these skills: {stray}. Put each in a group in "
        "formal/audits/what-is-worth-proving.md, or model it."
    )


def test_every_state_is_one_of_the_documented_ones():
    bad = {e["state"] for e in entries()} - STATES
    assert not bad, f"undocumented states: {sorted(bad)}"


@pytest.mark.parametrize(
    "skill", sorted(e["skill"] for e in entries() if e["state"] == "proved")
)
def test_a_proved_skill_has_a_model_and_a_replay(skill: str):
    """`proved` means a Lean model whose answers are replayed through the code.

    The directory under `formal/` that holds a model's exported table does not
    always share the skill's name (`formal/cnv-acmg/` for
    `cnv-acmg-classifier`), so what is checked is the Lean directory the README
    map names, and that some test under `tests/formal/` loads the skill's own
    Python rather than a copy of it.
    """
    directory = next((d for d, s in SKILL_OF_MODULE.items() if s == skill), None)
    assert directory, f"{skill} is recorded as proved but is in no README map"
    assert (LEAN_ROOT / "ClawBio" / directory).is_dir()
    named = f'"skills" / "{skill}"'
    replays = [
        p for p in (ROOT / "tests" / "formal").glob("test_*.py")
        if named in p.read_text(encoding="utf-8")
    ]
    assert replays, f"{skill} is recorded as proved, but no test in tests/formal/ loads it"


@pytest.mark.parametrize(
    "skill", sorted(e["skill"] for e in entries() if e["state"] == "ledgered")
)
def test_a_ledgered_skill_has_a_ledger(skill: str):
    path = ROOT / "formal" / "invariants" / f"{skill}.json"
    assert path.exists(), f"{skill} is recorded as ledgered with no {path.relative_to(ROOT)}"


def test_the_committed_file_is_current():
    result = subprocess.run(
        [sys.executable, str(ROOT / "formal" / "scripts" / "coverage.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr or result.stdout


def test_the_triage_group_header_matches_its_own_groups():
    """The 'Nothing to prove' count, against the group sizes below it.

    coverage.py parses the group bullets and not this header, so nothing else
    would notice the two drifting apart. They did: two skills moved out of the
    groups and the header kept the old number.
    """
    text = TRIAGE.read_text(encoding="utf-8")
    header = re.search(r"## Nothing to prove\s*\n\s*(\d+) skills\.", text)
    assert header, "the 'Nothing to prove' section no longer states a skill count"
    listed = sum(int(n) for n in re.findall(r"^- \*\*[^*]+\*\* \((\d+)\):", text, re.MULTILINE))
    assert int(header.group(1)) == listed, (
        f"the header says {header.group(1)} skills with nothing to prove, but the "
        f"group bullets below it list {listed}."
    )


PAGE = ROOT / "formal" / "explainer" / "scrutiny.html"


def test_the_findings_page_lists_the_same_skills_as_the_generated_coverage():
    """Section 04's table, against `coverage.generated.json`.

    The page is written by hand and the coverage file is generated, so the two
    drift silently: a skill that moves from audited to proved keeps its old row
    on a page whose whole claim is that it accounts for every skill.
    """
    entries = json.loads(COVERAGE.read_text(encoding="utf-8"))
    page = PAGE.read_text(encoding="utf-8")
    listed: dict[str, set[str]] = {}
    for state, names in re.findall(
        r'chip[^>]*">(\w[\w-]*)</span></td>\s*\n\s*<td class="num">\d+</td>.*?'
        r'<span class="skill">([^<]+)</span>',
        page,
        re.DOTALL,
    ):
        listed[state] = {name.strip() for name in names.split(",")}
    assert listed, "section 04's coverage table is no longer parseable"
    for state, names in listed.items():
        generated = {e["skill"] for e in entries if e["state"] == state}
        assert names == generated, (
            f"the page's {state!r} row and coverage.generated.json disagree. "
            f"Only on the page: {sorted(names - generated)}. "
            f"Only in the generated file: {sorted(generated - names)}."
        )
    states_on_page = set(listed)
    generated_states = {e["state"] for e in entries}
    assert states_on_page == generated_states, (
        f"the page shows states {sorted(states_on_page)} while the generated "
        f"file holds {sorted(generated_states)}."
    )
