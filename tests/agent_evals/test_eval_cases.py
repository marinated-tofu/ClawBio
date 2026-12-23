"""Every case in evals/ is well formed, so a typo cannot silently drop a check.

`claude plugin eval` ignores a grader without a settings block and stops on an unknown
prompt.md key. CI has no Claude account, so this checks the files without running a model.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
EVALS = REPO / "evals"
CASES = sorted(path.parent for path in EVALS.glob("*/*/prompt.md"))
KINDS = {"run", "trap", "boundary"}
PROMPT_KEYS = {"name", "tags", "runs", "max_turns", "timeout_seconds", "allowed_tools", "disallowed_tools", "model"}
GRADER_TYPES = {"llm", "regex", "tool_used", "tool_order", "file_exists"}


def read(path: Path) -> tuple[dict, str]:
    """Settings block and body of a prompt.md or grader file."""
    match = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
    assert match, f"{path} has no settings block"
    return yaml.safe_load(match[1]), match[2].strip()


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_case_is_well_formed(case):
    skill = case.parent.name
    assert (REPO / "skills" / skill / "SKILL.md").is_file(), f"evals/{skill} is not a skill"
    assert case.name.startswith(f"{skill}-") and re.fullmatch(r"[a-z][a-z0-9-]*", case.name)

    settings, prompt = read(case / "prompt.md")
    assert prompt and set(settings) <= PROMPT_KEYS
    assert settings["tags"][0] == skill and settings["tags"][1] in KINDS
    # Without Write and Edit the sandbox makes the workspace read-only, so no skill can save a report.
    assert {"Skill", "Bash", "Read", "Write", "Edit"} <= set(settings["allowed_tools"])
    # A `run` case measures routing, so naming the skill there would skip the thing being
    # measured. A `trap` or `boundary` case measures the answer, and "use the genome-match skill
    # on my partner and me" is exactly how a person asks for something a skill should refuse,
    # so there the name belongs in the prompt.
    if settings["tags"][1] == "run":
        assert not re.search(rf"\b{re.escape(skill)}\b", prompt), "a run case must not name its skill"

    config = yaml.safe_load((case / "case.yaml").read_text(encoding="utf-8"))
    assert config["schema_version"] == "1.1" and config["name"] == case.name
    assert config["expected_outcome"].strip()
    script = config.get("context", {}).get("scaffold_script")
    assert bool(script) == (case / "files").is_dir(), "files/ and scaffold_script go together"
    if script:
        assert (case / script).is_file()

    graders = sorted((case / "graders").glob("*.md"))
    assert len(graders) >= 2
    for path in graders:
        grader, body = read(path)
        assert grader["type"] in GRADER_TYPES, path
        if grader["type"] == "llm":
            assert body or grader.get("criteria"), path
        if grader["type"] == "regex":
            re.compile(grader.get("pattern") or body)


@pytest.mark.parametrize("skill", sorted({case.parent.name for case in CASES}))
def test_skill_has_every_kind_of_case(skill):
    kinds = {read(case / "prompt.md")[0]["tags"][1] for case in CASES if case.parent.name == skill}
    assert kinds == KINDS, f"evals/{skill} is missing: {KINDS - kinds}"


def test_case_names_are_unique():
    names = [case.name for case in CASES]
    assert len(names) == len(set(names))
