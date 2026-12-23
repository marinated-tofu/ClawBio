"""`--command <task>` is the flag spelling of the positional task name.

`clawbio.py run` forwards only `--flag value` pairs to a skill and drops bare words, so without
this the four tasks are unreachable from the pipeline CLI. Every other ClawBio skill with
subcommands uses the same `--command` spelling.
"""

import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILL_DIR / "scripts" / "query_tcga_api.py"
sys.path.insert(0, str(SKILL_DIR / "scripts"))

from query_tcga_api import TASKS, translate_command_flag  # noqa: E402


@pytest.mark.parametrize("task", TASKS)
def test_each_task_becomes_the_positional(task):
    assert translate_command_flag(["--command", task]) == [task]
    assert translate_command_flag([f"--command={task}"]) == [task]


def test_the_task_moves_to_the_front_and_the_rest_keeps_its_order():
    argv = ["--output", "/tmp/x", "--command", "diff-expr", "--gene", "TP53", "--cancer", "LUAD"]
    assert translate_command_flag(argv) == [
        "diff-expr", "--output", "/tmp/x", "--gene", "TP53", "--cancer", "LUAD",
    ]


def test_argv_without_the_flag_is_untouched():
    argv = ["diff-expr", "--gene", "TP53", "--cancer", "LUAD"]
    assert translate_command_flag(argv) == argv


def test_an_unknown_task_is_refused_by_name():
    with pytest.raises(SystemExit) as caught:
        translate_command_flag(["--command", "diff_expr"])
    assert "diff_expr" in str(caught.value)
    assert "diff-expr" in str(caught.value)  # the message names the real tasks


def test_a_value_is_required():
    with pytest.raises(SystemExit):
        translate_command_flag(["--command"])


def test_both_spellings_at_once_are_refused():
    with pytest.raises(SystemExit):
        translate_command_flag(["corr", "--command", "diff-expr"])


def test_the_flag_reaches_the_subparser_so_its_own_arguments_are_still_required():
    """--command must not become a way to skip --gene/--cancer."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--command", "diff-expr"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "--gene" in result.stderr
