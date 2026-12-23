"""`evals/COVERAGE.md` matches the repository, and no skill loses the checks it has.

The table is the honest answer to "which skills have been exercised by an agent, and
which have only unit tests". It is generated, so it can only mislead if it goes stale.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _module():
    spec = importlib.util.spec_from_file_location("eval_coverage", ROOT / "scripts" / "eval_coverage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_coverage_table_is_current():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "eval_coverage.py"), "--check"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_every_skill_with_a_case_has_all_three_kinds():
    """A skill with only happy-path cases scores well and shows nothing."""
    module = _module()
    skills = sorted(path.name for path in (ROOT / "skills").iterdir()
                    if path.is_dir() and not path.name.startswith("."))
    partial = {skill: counts for skill in skills
               if any((counts := module.cases_of(skill)).values()) and not all(counts.values())}
    assert not partial, f"missing a kind of case: {partial}"
