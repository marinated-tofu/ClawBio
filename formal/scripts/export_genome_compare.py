"""Export genome-compare's reference table to Lean, and its input space to JSON.

Two products, both derived by *running* the shipped code rather than by reading
it:

* `formal/lean/ClawBio/GenomeCompare/Reference.lean` — the `IBS_REFERENCE`
  table in ten-thousandths, the minimum site count, and one `Relationship`
  constructor per row. A row added, removed, reordered or revalued in the skill
  reaches the proofs without being retyped. The order is cross-checked by
  calling the real `_interpret_ibs` at each row's own value and confirming the
  row it names, so a table that is no longer descending, or a comparison whose
  direction changed, fails here.

* `formal/genome-compare/expected.generated.json` — every input of the three
  modelled spaces with the decision expected for it. The expectations here are a
  restatement of the rules, written against the exported constants and not
  against the skill's functions, so that
  `tests/formal/test_genome_compare_conformance.py` replaying them through the
  real `_ibs_at_site`, `_count_alt_alleles` and `_interpret_ibs` compares two
  independent encodings rather than the code with itself. The Lean model's own
  answers are checked against the same file by
  `formal/scripts/genome_compare_table.lean --check`, so the file sits between
  three encodings and any two of them drifting apart fails a check.

Usage: python formal/scripts/export_genome_compare.py [--check]
"""

from __future__ import annotations

import importlib.util
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "skills" / "genome-compare" / "genome_compare.py"
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "GenomeCompare" / "Reference.lean"
JSON_OUT = ROOT / "formal" / "genome-compare" / "expected.generated.json"

BASES = ("A", "C", "G", "T")
COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}
#: One unit of an IBS score in the model: a ten-thousandth.
SCALE = 10_000


def load_module():
    spec = importlib.util.spec_from_file_location("genome_compare", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ctor(relationship: str) -> str:
    """'Unrelated, same population' -> unrelatedSamePopulation."""
    cleaned = "".join(c if c.isalnum() or c == " " else " " for c in relationship)
    parts = cleaned.split()
    return parts[0].lower() + "".join(p.capitalize() for p in parts[1:])


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


# --------------------------------------------------------------------------- #
# The reference table, read out of the shipped module and cross-checked
# --------------------------------------------------------------------------- #


def reference_rows(module) -> list[tuple[str, int]]:
    """(relationship, ibs in ten-thousandths), in the module's own order."""
    rows = []
    for entry in module.IBS_REFERENCE:
        value = entry["ibs"] * SCALE
        if abs(value - round(value)) > 1e-6:
            raise SystemExit(
                f"IBS reference {entry['relationship']!r} = {entry['ibs']} is not a "
                f"whole number of ten-thousandths; the Lean model works on Int"
            )
        rows.append((str(entry["relationship"]), int(round(value))))
    return rows


def check_table_is_descending(rows: list[tuple[str, int]]) -> None:
    for (_, a), (_, b) in zip(rows, rows[1:]):
        if not a > b:
            raise SystemExit(f"IBS_REFERENCE is not strictly descending: {a} then {b}")


def check_interpretation_agrees(module, rows: list[tuple[str, int]]) -> None:
    """Run the real `_interpret_ibs` at each row's own value.

    The model reads the table as: a score at or above row i's value, and below
    row i-1's, names row i (and row i-1 beside it, except at the top). This
    confirms that reading against the shipped function rather than assuming it.
    """
    n = module.MIN_SITES_FOR_RELATIONSHIP
    for i, (relationship, value) in enumerate(rows):
        text = module._interpret_ibs(value / SCALE, n)
        if relationship.lower() not in text.lower():
            raise SystemExit(f"_interpret_ibs at {value} does not name {relationship!r}: {text}")
        if i == 0:
            if "consistent with" not in text:
                raise SystemExit(f"_interpret_ibs at the top row does not say 'consistent with': {text}")
        else:
            if "falls between" not in text:
                raise SystemExit(f"_interpret_ibs at row {i} does not say 'falls between': {text}")
            if rows[i - 1][0].lower() not in text.lower():
                raise SystemExit(f"_interpret_ibs at row {i} does not name the row above: {text}")
    below = module._interpret_ibs((rows[-1][1] - 1) / SCALE, n)
    if "below typical" not in below:
        raise SystemExit(f"a score under the last row is not reported as below it: {below}")
    refused = module._interpret_ibs(None, 0)
    if "No relationship is named" not in refused:
        raise SystemExit(f"no overlap is not refused: {refused}")


def render_lean(module) -> str:
    rows = reference_rows(module)
    check_table_is_descending(rows)
    check_interpretation_agrees(module, rows)
    min_sites = int(module.MIN_SITES_FOR_RELATIONSHIP)

    lines = [
        "-- Generated by formal/scripts/export_genome_compare.py from",
        "-- skills/genome-compare/genome_compare.py. Do not edit.",
        "--",
        "-- Derived by running the shipped code, not by reading it: every row's value",
        "-- is fed back through the real `_interpret_ibs`, which must name that row,",
        "-- and the row above it, in the order recorded here.",
        "",
        "namespace ClawBio.GenomeCompare",
        "",
        "/-- One row of `IBS_REFERENCE`. -/",
        "inductive Relationship where",
    ]
    lines += [f"  | {ctor(name)}" for name, _ in rows]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "/-- `IBS_REFERENCE`, in the module's own order: descending IBS. -/",
        "def allRelationships : List Relationship :=",
        "  [" + ", ".join(f"Relationship.{ctor(n)}" for n, _ in rows) + "]",
        "",
        "def relationshipName : Relationship → String",
    ]
    lines += [f"  | Relationship.{ctor(n)} => {lean_str(n)}" for n, _ in rows]
    lines += [
        "",
        "/-- Each row's typical IBS, in ten-thousandths. -/",
        "def referenceIbs : Relationship → Int",
    ]
    lines += [f"  | Relationship.{ctor(n)} => {v}" for n, v in rows]
    lines += [
        "",
        "/-- `IBS_REFERENCE` as the walk reads it: descending, with its value. -/",
        "def refTable : List (Relationship × Int) :=",
        "  [" + ", ".join(f"(Relationship.{ctor(n)}, {v})" for n, v in rows) + "]",
        "",
        "/-- `MIN_SITES_FOR_RELATIONSHIP`: the fewest comparable overlapping sites",
        "    that may carry a relationship claim. -/",
        f"def minSites : Nat := {min_sites}",
        "",
        "end ClawBio.GenomeCompare",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# The input spaces, and the decision expected for each input
# --------------------------------------------------------------------------- #


def all_genotypes() -> list[str]:
    """Every modelled call: four haploid, then sixteen diploid."""
    return list(BASES) + ["".join(p) for p in product(BASES, repeat=2)]


def expected_ibs(geno_a: str, geno_b: str) -> int | None:
    """Shared alleles out of two, or None when the two calls are not comparable.

    A restatement, not a call into the skill: one haploid call against one
    diploid call has no shared-allele count out of two, and a multiset match
    otherwise.
    """
    if len(geno_a) == 1 and len(geno_b) == 1:
        return 2 if geno_a == geno_b else 0
    if len(geno_a) < 2 or len(geno_b) < 2:
        return None
    remaining = list(geno_a[:2])
    shared = 0
    for allele in geno_b[:2]:
        if allele in remaining:
            remaining.remove(allele)
            shared += 1
    return shared


def ref_alt_pairs() -> list[tuple[str, str]]:
    return [(r, a) for r in BASES for a in BASES if r != a]


def expected_count_alt(geno: str, ref: str, alt: str) -> int | None:
    """Alt-allele dosage, or None when the site cannot be resolved."""
    if len(geno) < 2:
        return None
    if COMPLEMENT[ref] == alt:
        return None  # palindromic: strand is not recoverable from the call
    alleles = [geno[0], geno[1]]
    for want_ref, want_alt in ((ref, alt), (COMPLEMENT[ref], COMPLEMENT[alt])):
        n_alt = sum(1 for x in alleles if x == want_alt)
        n_ref = sum(1 for x in alleles if x == want_ref)
        if n_alt + n_ref == 2:
            return n_alt
    return None


def score_grid(rows: list[tuple[str, int]]) -> list[int]:
    """Every reference value and one ten-thousandth either side, plus zero."""
    grid: list[int] = []
    for _, value in rows:
        grid += [value - 1, value, value + 1]
    grid.append(0)
    return grid


def site_grid(min_sites: int) -> list[int]:
    return [0, 1, min_sites - 1, min_sites, min_sites + 1]


def interpret_inputs(rows: list[tuple[str, int]], min_sites: int) -> list[tuple[int, int]]:
    """(total shared alleles, comparable sites), physically reachable only.

    The total cannot be negative and cannot exceed two per site. At exactly
    `min_sites` sites a total of `v` is a score of `v` ten-thousandths, which is
    why the boundary rules are checked there.
    """
    out = []
    for n in site_grid(min_sites):
        for total in score_grid(rows):
            if 0 <= total <= 2 * n:
                out.append((total, n))
    return out


def expected_interpretation(
    rows: list[tuple[str, int]], min_sites: int, total: int, n: int
) -> dict:
    """What the interpretation layer answers, as a tagged object.

    `kind` is one of: `insufficient_sites` (no relationship named),
    `consistent_with` (the top row), `between` (two adjacent rows) and
    `below_table` (under the last row).
    """
    if n < min_sites:
        return {"kind": "insufficient_sites"}
    previous: str | None = None
    for name, value in rows:
        # `score >= value`, with the division taken out: total / (2n) >= value / 10000.
        if total * SCALE >= 2 * n * value:
            if previous is None:
                return {"kind": "consistent_with", "relationship": name}
            return {"kind": "between", "lower": name, "upper": previous}
        previous = name
    return {"kind": "below_table", "relationship": rows[-1][0]}


def _row(fields: list[tuple[str, str]]) -> str:
    """One JSON object on one line, in the exact spelling Lean emits.

    Written by hand rather than with `json.dumps` so that
    `formal/scripts/genome_compare_table.lean` can render the identical bytes
    from the Lean model and compare them to the committed file. A structural
    JSON writer on one side and a Lean `String.intercalate` on the other would
    differ in whitespace and never agree.
    """
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def _text(value: str | None) -> str:
    return "null" if value is None else '"' + value + '"'


def json_rows(module) -> list[str]:
    """Every input of the three modelled spaces, with its expected decision."""
    rows_ref = reference_rows(module)
    min_sites = int(module.MIN_SITES_FOR_RELATIONSHIP)
    genotypes = all_genotypes()
    rows: list[str] = []

    for a, b in product(genotypes, repeat=2):
        rows.append(_row([
            ("space", '"ibs"'),
            ("geno_a", _text(a)),
            ("geno_b", _text(b)),
            ("ibs", _num(expected_ibs(a, b))),
        ]))

    for geno in (g for g in genotypes if len(g) == 2):
        for ref, alt in ref_alt_pairs():
            rows.append(_row([
                ("space", '"count_alt"'),
                ("geno", _text(geno)),
                ("ref", _text(ref)),
                ("alt", _text(alt)),
                ("dosage", _num(expected_count_alt(geno, ref, alt))),
            ]))

    for total, n in interpret_inputs(rows_ref, min_sites):
        verdict = expected_interpretation(rows_ref, min_sites, total, n)
        rows.append(_row([
            ("space", '"interpret"'),
            ("total_ibs", str(total)),
            ("n_overlap", str(n)),
            ("kind", _text(verdict["kind"])),
            ("relationship", _text(verdict.get("relationship") or verdict.get("lower"))),
            ("upper", _text(verdict.get("upper"))),
        ]))

    return rows


def render_json(module) -> str:
    return "[" + ",\n".join(json_rows(module)) + "]\n"


def main() -> None:
    module = load_module()
    products = [(LEAN_OUT, render_lean(module)), (JSON_OUT, render_json(module))]
    if "--check" in sys.argv:
        stale = [
            str(path)
            for path, text in products
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit(
                "stale, run python formal/scripts/export_genome_compare.py: "
                + ", ".join(stale)
            )
        for path, _ in products:
            print(f"{path} is up to date")
        return
    for path, text in products:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
