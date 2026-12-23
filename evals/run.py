#!/usr/bin/env python3
"""Run the agent evals in this folder with `claude plugin eval`.

    uv run python evals/run.py --skill clinpgx            # one skill
    uv run python evals/run.py --case clinpgx-no-network  # one case
    uv run python evals/run.py --runs 3 -j 4              # everything, 3 trials each

These are real model runs and use your Claude account.

`claude plugin eval` refuses a plugin folder that holds hard links or more than
20,000 files, and a checkout with a `.venv` has both. So this script copies the
files git knows about to a temporary folder and evaluates that copy, with a
`python` and `uv` on PATH that both use the environment running this script.
Extra arguments go to `claude plugin eval` unchanged.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

UV_SHIM = """#!/usr/bin/env bash
# `uv run [flags] cmd...` without creating a .venv inside the plugin copy.
[ "$1" = run ] || exit 0
shift
while [ $# -gt 0 ]; do
  case "$1" in
    --extra|--with|--python|-p) shift 2 ;;
    -*) shift ;;
    *) break ;;
  esac
done
exec "$@"
"""


def stage(dest: Path, only: list[str]) -> None:
    """Copy tracked and new, non-ignored files, so no .venv, output or cache comes along.

    With `only`, other skills' cases stay behind: one malformed case stops the whole suite.
    """
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO, capture_output=True, check=True,
    ).stdout.decode().split("\0")
    for name in filter(None, listed):
        parts = Path(name).parts
        if only and parts[0] == "evals" and len(parts) > 2 and parts[1] not in only:
            continue
        source = REPO / name
        if source.is_file():
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def shims(dest: Path) -> None:
    dest.mkdir(parents=True)
    for name in ("python", "python3"):
        path = dest / name
        path.write_text(f'#!/usr/bin/env bash\nexec "{sys.executable}" "$@"\n')
        path.chmod(0o755)
    (dest / "uv").write_text(UV_SHIM)
    (dest / "uv").chmod(0o755)


def summarise(result: dict) -> str:
    ablated = any(case["arms"].get("without") for case in result["cases"])
    header = "| Case | Score | Trials passed | Failed checks |"
    if ablated:
        # Without the skills the agent still answers, so a case both arms pass measures nothing
        # about this skill; the gap between the arms is what the case is actually worth.
        header = "| Case | Score | Without the skills | Trials passed | Failed checks |"
    lines = [header, "|---|---:|---:|---:|---|" if ablated else "|---|---:|---:|---|"]
    for case in result["cases"]:
        trials = case["arms"].get("with", [])
        baseline = case["arms"].get("without") or []
        without = (f"{sum(t['score'] for t in baseline) / len(baseline):.2f}"
                   if baseline else "")
        failed: dict[str, int] = {}
        for trial in trials:
            if trial.get("error"):
                failed[f"error: {trial['error'][:80]}"] = failed.get(f"error: {trial['error'][:80]}", 0) + 1
            for grader in trial.get("graders", []):
                if not grader.get("passed", True) and grader.get("scored", True):
                    failed[grader["name"]] = failed.get(grader["name"], 0) + 1
        passed = sum(bool(t.get("passed")) for t in trials)
        lines.append(f"| {case['name']} | {case['aggregates']['score']:.2f} | "
                     + (f"{without} | " if ablated else "")
                     + f"{passed}/{len(trials)} | "
                     + ", ".join(f"{k} (x{v})" for k, v in failed.items()) + " |")
    delta = result["aggregates"].get("meanDelta")
    if delta is not None:
        lines += ["", f"Mean gain from the skills: {delta:+.2f}."]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skill", action="append", default=[], help="only this skill's cases (repeatable)")
    parser.add_argument("--case", help="only cases whose name matches this glob")
    parser.add_argument("--runs", type=int, default=1, help="trials per case (default 1)")
    parser.add_argument("-j", "--concurrency", type=int, default=4)
    parser.add_argument("--ablation", default="none", choices=["none", "with-without"],
                        help="with-without also runs each case without the skills")
    parser.add_argument("--output", type=Path, default=REPO / "output" / "evals")
    args, extra = parser.parse_known_args()

    args.output.mkdir(parents=True, exist_ok=True)
    result_path = args.output.resolve() / "result.json"
    # The eval sandbox lets a run write only to its own workspace, but also denies all of /tmp,
    # which wins if the workspace is there. So keep both under the user's cache folder.
    cache = Path.home() / ".cache" / "clawbio-evals"
    cache.mkdir(parents=True, exist_ok=True)
    # --keep-temp is for reading a failing trial's trace afterwards, so the staging directory has to
    # survive too: the traces live inside it, and deleting it on the way out takes them with it.
    keep = "--keep-temp" in extra
    with contextlib.ExitStack() as stack:
        if keep:
            tmp = tempfile.mkdtemp(dir=cache)
            print(f"keeping {tmp}")
        else:
            tmp = stack.enter_context(tempfile.TemporaryDirectory(dir=cache))
        plugin = Path(tmp) / "clawbio"
        stage(plugin, args.skill)
        shims(Path(tmp) / "bin")
        command = ["claude", "plugin", "eval", str(plugin), "--trust-plugin", "--scaffold", "--no-publish",
                   "--allow-tools", "Bash", "Write", "Edit", "--ablation", args.ablation, "--runs", str(args.runs),
                   "-j", str(args.concurrency), "--output-dir", str(args.output.resolve()),
                   "--json", str(result_path)]
        for skill in args.skill:
            command += ["--tag", skill]
        if args.case:
            command += ["--case", args.case]
        env = {**os.environ, "TMPDIR": tmp, "PATH": f"{Path(tmp) / 'bin'}{os.pathsep}{os.environ['PATH']}"}
        code = subprocess.run(command + extra, env=env).returncode
    if result_path.exists():
        summary = summarise(json.loads(result_path.read_text()))
        (args.output / "summary.md").write_text(summary + "\n")
        print(summary)
    return code


if __name__ == "__main__":
    sys.exit(main())
