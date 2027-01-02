"""Export rare-high-impact-variants' bands and terms to Lean, and its space to JSON.

Two products, both derived by *running* the shipped code rather than by reading
it:

* `formal/lean/ClawBio/RareHighImpact/Terms.lean` — the two rarity cutoffs in
  millionths, and, for each genotype and consequence annotation the model
  covers, what the real `_carries_alt`, `_zygosity`, `_consequence_terms` and
  `_is_high_impact` answer for it. A cutoff changed or a loss-of-function term
  added or removed in the skill reaches the proofs without being retyped, and a
  consequence string whose classification moves fails here rather than leaving
  a stale constant behind in Lean.

* `formal/rare-high-impact-variants/expected.generated.json` — every input of
  the two modelled spaces with the decision expected for it. The expectations
  are a restatement of the banding and counting rules written against the
  exported cutoffs, independent of both the skill's functions and the Lean
  model, so that `tests/formal/test_rare_high_impact_conformance.py` replaying
  them through the real `run_analysis` compares two encodings rather than the
  code with itself, and
  `formal/scripts/rare_high_impact_table.lean --check` ties the same file to the
  model.

Usage: python formal/scripts/export_rare_high_impact_variants.py [--check]
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = (
    ROOT / "skills" / "rare-high-impact-variants" / "rare_high_impact_variants.py"
)
LEAN_OUT = ROOT / "formal" / "lean" / "ClawBio" / "RareHighImpact" / "Terms.lean"
JSON_OUT = ROOT / "formal" / "rare-high-impact-variants" / "expected.generated.json"

#: One unit of an allele frequency in the model: a millionth.
SCALE = 1_000_000

#: The genotype strings the model covers, with the Lean constructor for each.
#: Chosen to exercise every branch of `_carries_alt` and `_zygosity`: reference,
#: heterozygous, homozygous alternate, a hemizygous single-allele call on X, a
#: whole no-call, a half no-call, a phased call, and a multi-allelic genotype.
GENOTYPES: list[tuple[str, str]] = [
    ("homRef", "0/0"),
    ("het", "0/1"),
    ("homAlt", "1/1"),
    ("hemiAlt", "1"),
    ("noCall", "./."),
    ("halfNoCall", "./1"),
    ("phasedHet", "0|1"),
    ("multiAllelic", "1/2"),
]

#: The consequence annotations the model covers, with the Lean constructor for
#: each: none at all, a MODERATE term, the LOW-impact splice term whose name
#: contains a loss-of-function term as a substring, a ClinVar MC loss-of-function
#: term, and a VEP term list with loss of function beside a non-LoF term.
ANNOTATIONS: list[tuple[str, str]] = [
    ("absent", ""),
    ("missense", "SO:0001583|missense_variant"),
    ("spliceDonorRegion", "splice_donor_region_variant"),
    ("nonsense", "SO:0001587|nonsense"),
    ("stopGainedWithSpliceRegion", "stop_gained&splice_region_variant"),
]


def load_module():
    spec = importlib.util.spec_from_file_location("rare_high_impact_variants", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def millionths(value: float, what: str) -> int:
    scaled = value * SCALE
    if abs(scaled - round(scaled)) > 1e-6:
        raise SystemExit(
            f"{what} = {value} is not a whole number of millionths; the Lean model "
            f"works on Int and would have to round a proof"
        )
    return int(round(scaled))


def derive(module) -> dict:
    """Run the shipped predicates on every modelled value."""
    carries = {name: bool(module._carries_alt(text)) for name, text in GENOTYPES}
    zygosity = {name: str(module._zygosity(text)) for name, text in GENOTYPES}
    annotated = {
        name: bool(module._consequence_terms(text)) for name, text in ANNOTATIONS
    }
    high = {name: bool(module._is_high_impact(text)) for name, text in ANNOTATIONS}

    for name in annotated:
        if high[name] and not annotated[name]:
            raise SystemExit(
                f"{name!r} is high-impact but carries no consequence term: the "
                f"headline count could then exceed the annotated count"
            )
    if not any(carries.values()) or all(carries.values()):
        raise SystemExit("the genotype set does not exercise both sides of _carries_alt")
    if set(zygosity.values()) != {"hom", "het"}:
        raise SystemExit(f"_zygosity no longer answers hom/het: {sorted(set(zygosity.values()))}")
    if not any(high.values()) or all(high.values()):
        raise SystemExit("the annotation set does not exercise both sides of _is_high_impact")
    if not any(annotated[n] and not high[n] for n in annotated):
        raise SystemExit("no annotation is annotated but not high-impact")

    max_af = millionths(module.DEFAULT_MAX_AF, "DEFAULT_MAX_AF")
    ultra = millionths(module.ULTRA_RARE_AF, "ULTRA_RARE_AF")
    if not 0 < ultra < max_af:
        raise SystemExit(f"the cutoffs are not ordered: ultra {ultra}, max {max_af}")
    return {
        "carries": carries,
        "zygosity": zygosity,
        "annotated": annotated,
        "high": high,
        "max_af": max_af,
        "ultra_rare_af": ultra,
        "terms": sorted(module.HIGH_IMPACT_TERM_SET),
    }


def render_lean(module) -> str:
    d = derive(module)
    lines = [
        "-- Generated by formal/scripts/export_rare_high_impact_variants.py from",
        "-- skills/rare-high-impact-variants/rare_high_impact_variants.py. Do not edit.",
        "--",
        "-- Derived by running the shipped code, not by reading it: every genotype",
        "-- string below was passed through the real `_carries_alt` and `_zygosity`,",
        "-- and every consequence string through `_consequence_terms` and",
        "-- `_is_high_impact`, and the answers are what is recorded here.",
        "",
        "namespace ClawBio.RareHighImpact",
        "",
        "/-- Zygosity as `_zygosity` reports it. -/",
        "inductive Zygosity where",
        "  | hom",
        "  | het",
        "  deriving DecidableEq, Repr",
        "",
        "def zygosityName : Zygosity → String",
        '  | Zygosity.hom => "hom"',
        '  | Zygosity.het => "het"',
        "",
        "/-- The genotype calls the model covers. -/",
        "inductive Gt where",
    ]
    lines += [f"  | {name}" for name, _ in GENOTYPES]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "def allGts : List Gt :=",
        "  [" + ", ".join(f"Gt.{name}" for name, _ in GENOTYPES) + "]",
        "",
        "/-- The VCF `GT` field each constructor stands for. -/",
        "def gtText : Gt → String",
    ]
    lines += [f"  | Gt.{name} => {lean_str(text)}" for name, text in GENOTYPES]
    lines += ["", "/-- `_carries_alt`. -/", "def carriesAlt : Gt → Bool"]
    lines += [
        f"  | Gt.{name} => {'true' if d['carries'][name] else 'false'}"
        for name, _ in GENOTYPES
    ]
    lines += ["", "/-- `_zygosity`. -/", "def zygosityOf : Gt → Zygosity"]
    lines += [
        f"  | Gt.{name} => Zygosity.{d['zygosity'][name]}" for name, _ in GENOTYPES
    ]
    lines += [
        "",
        "/-- The consequence annotations the model covers. -/",
        "inductive Annotation where",
    ]
    lines += [f"  | {name}" for name, _ in ANNOTATIONS]
    lines += [
        "  deriving DecidableEq, Repr",
        "",
        "def allAnnotations : List Annotation :=",
        "  [" + ", ".join(f"Annotation.{name}" for name, _ in ANNOTATIONS) + "]",
        "",
        "/-- The INFO consequence string each constructor stands for. -/",
        "def annotationText : Annotation → String",
    ]
    lines += [f"  | Annotation.{name} => {lean_str(text)}" for name, text in ANNOTATIONS]
    lines += [
        "",
        "/-- Whether `_consequence_terms` finds any whole term at all. An input",
        "    where no record is annotated is refused rather than counted. -/",
        "def annotated : Annotation → Bool",
    ]
    lines += [
        f"  | Annotation.{name} => {'true' if d['annotated'][name] else 'false'}"
        for name, _ in ANNOTATIONS
    ]
    lines += [
        "",
        "/-- `_is_high_impact`: whether a whole loss-of-function term is present.",
        "    The terms are "
        + ", ".join(d["terms"])
        + ". -/",
        "def highImpact : Annotation → Bool",
    ]
    lines += [
        f"  | Annotation.{name} => {'true' if d['high'][name] else 'false'}"
        for name, _ in ANNOTATIONS
    ]
    lines += [
        "",
        "/-- `DEFAULT_MAX_AF`, in millionths: at or above this a high-impact",
        "    variant is common, not rare. -/",
        f"def defaultMaxAf : Int := {d['max_af']}",
        "",
        "/-- `ULTRA_RARE_AF`, in millionths: below this a rare variant is",
        "    ultra-rare. -/",
        f"def ultraRareAf : Int := {d['ultra_rare_af']}",
        "",
        "end ClawBio.RareHighImpact",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# The input spaces, and the decision expected for each input
# --------------------------------------------------------------------------- #

#: Allele frequencies in millionths: absent, then each cutoff and one millionth
#: either side, plus the ends of the range.
AF_GRID: list[int | None] = [None, 0, 999, 1_000, 1_001, 9_999, 10_000, 10_001, 500_000, 1_000_000]

#: A record that is annotated and not carried. Prefixed to the band space so the
#: input is never the "nothing is annotated" refusal, and so the variant under
#: test is the only thing the counts can come from.
SENTINEL = ("homRef", "missense", None)


def variants() -> list[tuple[str, str, int | None]]:
    return [
        (gt, annotation, af)
        for gt, _ in GENOTYPES
        for annotation, _ in ANNOTATIONS
        for af in AF_GRID
    ]


def expected_band(d: dict, variant: tuple[str, str, int | None], max_af: int) -> str:
    """Which bucket `run_analysis` puts one record in. A restatement."""
    gt, annotation, af = variant
    if not d["carries"][gt]:
        return "not_carried"
    if not d["high"][annotation]:
        return "carried_not_high_impact"
    if af is None:
        return "frequency_unknown"
    if af >= max_af:
        return "common"
    return "ultra_rare" if af < d["ultra_rare_af"] else "rare"


def expected_summary(d: dict, vs: list[tuple[str, str, int | None]], max_af: int) -> dict | None:
    """The counts `run_analysis` reports, or None when it refuses the input."""
    if vs and not any(d["annotated"][a] for _, a, _ in vs):
        return None
    bands = [expected_band(d, v, max_af) for v in vs]
    return {
        "processed": len(vs),
        "carried": sum(1 for gt, _, _ in vs if d["carries"][gt]),
        "annotated_carried": sum(
            1 for gt, a, _ in vs if d["carries"][gt] and d["annotated"][a]
        ),
        "high_impact_carried": sum(
            1 for gt, a, _ in vs if d["carries"][gt] and d["high"][a]
        ),
        "headline": sum(1 for b in bands if b in ("ultra_rare", "rare")),
        "ultra_rare": bands.count("ultra_rare"),
        "rare": bands.count("rare"),
        "frequency_unknown": bands.count("frequency_unknown"),
        "common": bands.count("common"),
    }


def probe_variants() -> list[tuple[str, str, int | None]]:
    """One record per band, plus an unannotated one, to build pairs from."""
    return [
        ("homRef", "nonsense", 500),            # not carried
        ("het", "missense", 500),               # carried, not loss of function
        ("het", "nonsense", 999),               # ultra-rare
        ("het", "nonsense", 1_000),             # rare
        ("homAlt", "nonsense", None),           # frequency unknown
        ("het", "stopGainedWithSpliceRegion", 10_000),  # common
        ("het", "absent", None),                # no consequence annotation at all
    ]


def variant_lists() -> list[list[tuple[str, str, int | None]]]:
    probes = probe_variants()
    return (
        [[]]
        + [[v] for v in variants()]
        + [[a, b] for a in probes for b in probes]
    )


def _row(fields: list[tuple[str, str]]) -> str:
    """One JSON object on one line, in the exact spelling Lean emits."""
    return "{" + ",".join(f'"{k}":{v}' for k, v in fields) + "}"


def _num(value: int | None) -> str:
    return "null" if value is None else str(value)


def variant_json(d: dict, variant: tuple[str, str, int | None]) -> str:
    gt, annotation, af = variant
    texts = dict(GENOTYPES)
    annotation_texts = dict(ANNOTATIONS)
    return _row([
        ("gt", '"' + texts[gt] + '"'),
        ("consequence", '"' + annotation_texts[annotation] + '"'),
        ("af_millionths", _num(af)),
    ])


def json_rows(module) -> list[str]:
    d = derive(module)
    max_af = d["max_af"]
    rows: list[str] = []

    for variant in variants():
        rows.append(_row([
            ("space", '"band"'),
            ("sentinel", variant_json(d, SENTINEL)),
            ("variant", variant_json(d, variant)),
            ("band", '"' + expected_band(d, variant, max_af) + '"'),
            ("zygosity", '"' + d["zygosity"][variant[0]] + '"'),
        ]))

    for vs in variant_lists():
        summary = expected_summary(d, vs, max_af)
        fields = [
            ("space", '"summary"'),
            ("variants", "[" + ",".join(variant_json(d, v) for v in vs) + "]"),
            ("outcome", '"refused"' if summary is None else '"reported"'),
        ]
        keys = ("processed", "carried", "annotated_carried", "high_impact_carried",
                "headline", "ultra_rare", "rare", "frequency_unknown", "common")
        fields += [(k, _num(None if summary is None else summary[k])) for k in keys]
        rows.append(_row(fields))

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
                "stale, run python formal/scripts/export_rare_high_impact_variants.py: "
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
