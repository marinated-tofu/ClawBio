"""Write `formal/coverage.generated.json`: what each skill in the library got.

"All skills" is a claim nobody can check by reading, so it is written down per
skill and checked by `tests/formal/test_coverage.py`, which fails if a skill
appears twice, is missing, or is in a state the files do not support.

    uv run --no-sync python formal/scripts/coverage.py
    uv run --no-sync python formal/scripts/coverage.py --check

The five states, strongest first:

    proved     a Lean model in formal/lean/ClawBio/, with every input replayed
               through the real Python by a test in tests/formal/
    ledgered   no Lean model, but an invariant ledger in formal/invariants/
               listing what is proved, tested, broken or unchecked
    audited    a read-only audit ran the real code looking for the six
               recurring defect patterns; the findings are in formal/audits/
    thin       a real decision whose inputs are float statistics with no exact
               fixed-unit counterpart, so Lean would have to model a different
               function; Hypothesis against the real code is the strongest
               available
    no-logic   a fetcher, a wrapper around another tool, a renderer, an
               orchestrator, or no implementation at all

and `planned`, for a skill the triage found worth modelling that has no model
yet. `unclassified` means no sweep reached the skill at all, which is the state
this file exists to make visible.

A skill that is both proved and audited is recorded as proved: the states are
a ladder, not a set of tags.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "formal" / "coverage.generated.json"
TRIAGE = ROOT / "formal" / "audits" / "what-is-worth-proving.md"
DESCRIBED = ROOT / "tests" / "formal" / "test_lean_tree_is_described.py"

#: A table row in the triage, split into its cells. The worth-modelling table
#: numbers its rows, so the skill is the second cell there and the first in the
#: float-statistic table; a row whose decision is shared names several skills
#: in that cell, comma separated.
ROW_RE = re.compile(r"^\|(.+)\|\s*$")
#: "- **Wrappers around another tool** (22): a, b, c." in the triage.
GROUP_RE = re.compile(r"^- \*\*(.+?)\*\* \(\d+\): (.*)")
#: '    "Marker": "marker-dominance-mapper",' in the test that maps them.
MODEL_RE = re.compile(r'^\s*"\w+": "([\w-]+)",')


def skills() -> list[str]:
    return sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir())


def triage_sections() -> dict[str, list[str]]:
    """The triage's three headed sections, by heading."""
    out: dict[str, list[str]] = {}
    heading = None
    for line in TRIAGE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line.removeprefix("## ").strip()
            out[heading] = []
        elif heading:
            out[heading].append(line)
    return out


def classify() -> list[dict[str, str]]:
    known = set(skills())
    sections = triage_sections()

    def rows_of(heading: str, column: int) -> set[str]:
        body = next(v for k, v in sections.items() if k.startswith(heading))
        cells = (
            m.group(1).split("|")[column]
            for line in body
            if (m := ROW_RE.match(line)) and len(m.group(1).split("|")) > column
        )
        return {name.strip().strip("`") for cell in cells for name in cell.split(",")} & known

    def groups_of(heading: str) -> dict[str, str]:
        body = next(v for k, v in sections.items() if k.startswith(heading))
        out = {}
        for line in body:
            if m := GROUP_RE.match(line):
                for item in m.group(2).rstrip(".").split(", "):
                    name = item.split(" (")[0].strip().strip("`")
                    if name in known:
                        out[name] = m.group(1)
        return out

    worth_modelling = rows_of("Worth modelling", 1)
    thin = rows_of("A real decision", 0)
    no_logic = groups_of("Nothing to prove")
    modelled = {
        m.group(1) for line in DESCRIBED.read_text(encoding="utf-8").splitlines()
        if (m := MODEL_RE.match(line))
    }
    ledgered = {p.stem for p in (ROOT / "formal" / "invariants").glob("*.json")}
    audited: set[str] = set()
    for path in (ROOT / "formal" / "audits").glob("*-skills.md"):
        text = path.read_text(encoding="utf-8")
        audited |= {m.group(1) for m in re.finditer(r"\| *\d+ \| *([\w-]+) \|", text)}
        audited |= {m.group(1) for m in re.finditer(r"\*\*([\w-]+)\*\*", text)}
    audited &= known

    out = []
    for name in skills():
        if name in modelled:
            state, note = "proved", "Lean model, every input replayed through the real code"
        elif name in ledgered:
            state, note = "ledgered", "invariant ledger in formal/invariants/"
        elif name in audited:
            state, note = "audited", "read-only audit against the real code"
        elif name in thin:
            state, note = "thin", "real decision, float statistics in the way"
        elif name in no_logic:
            state, note = "no-logic", no_logic[name].lower()
        elif name in worth_modelling:
            state, note = "planned", "a decision worth modelling, not modelled yet"
        else:
            state, note = "unclassified", "not reached by any sweep"
        out.append({"skill": name, "state": state, "note": note})
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the committed file is stale")
    args = parser.parse_args()

    fresh = json.dumps(classify(), indent=2) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != fresh:
            print(f"{OUT} is stale; run this script without --check", file=sys.stderr)
            return 1
        print(f"{OUT} is up to date")
        return 0
    OUT.write_text(fresh, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
