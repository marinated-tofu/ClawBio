"""Check the invariant ledgers in formal/invariants/ against the repository.

A ledger that names a theorem or a test which does not exist is worse than no
ledger: it reads as evidence and is not. Every claim below is checked against
the files it names, so a renamed test or a deleted theorem fails here rather
than being discovered by whoever trusted the ledger.

The ledgers are the record of what this repository's own code is known to do.
One entry per invariant, with a status:

    proved      a Lean theorem in formal/lean/ carries it
    tested      a pytest or Hypothesis property carries it
    broken      a real defect, deliberately not patched, with the input named
    unchecked   nothing in the repository establishes it

Needs no Lean: the Lean side is checked by grepping for the theorem names.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
#: A fragment of `evidence` that is a file, rather than prose about one.
PATH_RE = re.compile(r"^[\w./-]+\.(?:py|json|lean|md|txt|csv)(?:::[\w\[\]./-]+)?$")
LEDGERS = sorted((ROOT / "formal" / "invariants").glob("*.json"))
STATUSES = {"proved", "tested", "broken", "unchecked"}
KEYS = {"id", "rule", "where", "status", "scope", "evidence"}

LEAN_SOURCE = "\n".join(
    p.read_text(encoding="utf-8")
    for p in sorted((ROOT / "formal" / "lean" / "ClawBio").rglob("*.lean"))
)


def ledger_ids() -> list[str]:
    return [p.stem for p in LEDGERS]


def entries(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_there_is_a_ledger_for_every_modelled_skill():
    """A skill with Lean proofs has a ledger saying what they cover."""
    modelled = {
        "Pharmgx": "pharmgx-reporter",
        "Cnv": "cnv-acmg-classifier",
        "Marker": "marker-dominance-mapper",
        "Prs": "gwas-prs",
        "Nutrigx": "nutrigx",
        "Crispr": "crispr-screen-triage",
        "Equity": "equity-scorer",
        "SampleQc": "sample-qc-triage",
    }
    have = set(ledger_ids())
    missing = [
        skill
        for module, skill in modelled.items()
        if (ROOT / "formal" / "lean" / "ClawBio" / module).is_dir() and skill not in have
    ]
    assert missing == [], missing


@pytest.mark.parametrize("name", ledger_ids())
def test_every_entry_has_the_fields_and_a_known_status(name):
    path = ROOT / "formal" / "invariants" / f"{name}.json"
    rows = entries(path)
    assert rows, f"{name}.json is empty"
    seen = set()
    for row in rows:
        assert set(row) <= KEYS, (row.get("id"), set(row) - KEYS)
        for required in ("id", "rule", "where", "status"):
            assert row.get(required), (name, row.get("id"), required)
        assert row["status"] in STATUSES, (row["id"], row["status"])
        assert row["id"] not in seen, f"duplicate id {row['id']}"
        seen.add(row["id"])


@pytest.mark.parametrize("name", ledger_ids())
def test_a_proved_or_tested_entry_cites_evidence(name):
    """The two statuses that claim something must say what carries it."""
    for row in entries(ROOT / "formal" / "invariants" / f"{name}.json"):
        if row["status"] in ("proved", "tested"):
            assert row.get("evidence"), (name, row["id"])
        if row["status"] == "unchecked":
            # Nothing establishes it, so `evidence` may say where one looked
            # and found nothing, but it must not name a theorem or a test:
            # that would contradict the status.
            cited = str(row.get("evidence", ""))
            assert "ClawBio." not in cited and "::" not in cited, (name, row["id"])


@pytest.mark.parametrize("name", ledger_ids())
def test_every_lean_theorem_named_exists(name):
    missing = []
    for row in entries(ROOT / "formal" / "invariants" / f"{name}.json"):
        for item in str(row.get("evidence", "")).split(", "):
            item = item.strip()
            if not item.startswith("ClawBio."):
                continue
            theorem = item.rsplit(".", 1)[1]
            if not re.search(rf"theorem\s+{re.escape(theorem)}\b", LEAN_SOURCE):
                missing.append((row["id"], item))
    assert missing == [], missing


@pytest.mark.parametrize("name", ledger_ids())
def test_every_path_named_exists(name):
    missing = []
    for row in entries(ROOT / "formal" / "invariants" / f"{name}.json"):
        candidates = [str(row["where"]).split(":")[0]]
        candidates += [
            item.strip().split("::")[0]
            for item in str(row.get("evidence", "")).split(", ")
            if PATH_RE.match(item.strip())
        ]
        for candidate in candidates:
            if candidate and not (ROOT / candidate).exists():
                missing.append((row["id"], candidate))
    assert missing == [], missing


@pytest.mark.slow
def test_every_pytest_node_named_collects():
    """A node id in a ledger must be a test pytest can find and run.

    One collection run for every ledger at once: pytest start-up dominates.
    """
    nodes: list[str] = []
    for path in LEDGERS:
        for row in entries(path):
            nodes += [
                item.strip()
                for item in str(row.get("evidence", "")).split(", ")
                if "::" in item and PATH_RE.match(item.strip())
            ]
    if not nodes:
        pytest.skip("no pytest node ids cited")
    files = sorted({node.split("::")[0] for node in nodes})
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:randomly", *files],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-2000:]
    assert [node for node in nodes if node not in run.stdout] == []


@pytest.mark.parametrize("name", ledger_ids())
def test_a_broken_entry_names_the_input_that_breaks_it(name):
    """`broken` is a finding on the record, so it has to be reproducible."""
    for row in entries(ROOT / "formal" / "invariants" / f"{name}.json"):
        if row["status"] == "broken":
            said = f"{row.get('scope', '')} {row.get('evidence', '')}".strip()
            assert len(said) > 40, (name, row["id"], "says too little to reproduce")
