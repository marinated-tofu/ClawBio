"""How clawbio.common.reproducibility renders a replayable command line.

`write_portable_commands_sh` turns a ReproCommand into reproducibility/commands.sh. ReproPath
arguments become "$CLAWBIO_ROOT/..." or "$OUTPUT_DIR/..." expansions; these tests cover the plain
string arguments beside them, which went in verbatim and so replayed wrongly when a value carried
a space, a glob or a quote.
"""

from __future__ import annotations

from clawbio.common.reproducibility import ReproCommand, ReproPath, write_portable_commands_sh


def commands_text(tmp_path, args, repo_root=None):
    write_portable_commands_sh(
        tmp_path,
        ReproCommand(script_path="skills/de-summary/de_summary.py", args=args),
        repo_root=repo_root or tmp_path,
    )
    text = (tmp_path / "reproducibility" / "commands.sh").read_text()
    # Each argument sits on its own continuation line; join them so a test can read the command.
    return text.replace(" \\\n ", "")


def test_a_value_with_a_space_is_quoted(tmp_path):
    """`--comparison 'up = higher in tumour than normal'` is an ordinary de-summary run."""
    text = commands_text(tmp_path, ["--comparison", "up = higher in tumour than normal"])
    assert "'up = higher in tumour than normal'" in text


def test_a_plain_flag_is_left_as_it_is(tmp_path):
    text = commands_text(tmp_path, ["--demo", "--top-n", "20"])
    assert "--demo" in text and "'--demo'" not in text
    assert " 20" in text and "'20'" not in text


def test_a_value_with_a_glob_is_quoted(tmp_path):
    """Unquoted, the shell would expand this against whatever is in the replay directory."""
    text = commands_text(tmp_path, ["--genes", "TP53,EGFR*"])
    assert "'TP53,EGFR*'" in text


def test_a_shell_expansion_written_by_the_caller_is_left_alone(tmp_path):
    """Some skills build their own "$CLAWBIO_ROOT/..." argument; quoting would replay the dollar."""
    text = commands_text(tmp_path, ['"$CLAWBIO_ROOT"/skills/x/panel.tsv'])
    assert '"$CLAWBIO_ROOT"/skills/x/panel.tsv' in text


def test_repro_paths_still_become_expansions(tmp_path):
    text = commands_text(tmp_path, ["--output", ReproPath(tmp_path, anchor="output_dir")])
    assert '"$OUTPUT_DIR"' in text


def test_a_value_the_caller_already_quoted_is_not_quoted_twice(tmp_path):
    """clinical-trial-finder hands over `"'United States'"`, quotes included."""
    text = commands_text(tmp_path, ["--country", "'United States'"])
    assert "--country 'United States'" in text


def test_a_value_holding_a_quote_is_still_quoted(tmp_path):
    """An apostrophe inside the value is not the caller quoting it, and must survive replay."""
    import shlex as _shlex

    text = commands_text(tmp_path, ["--note", "Crohn's disease"])
    line = [one for one in text.splitlines() if "--note" in one][0]
    assert "Crohn's disease" in _shlex.split(line)
