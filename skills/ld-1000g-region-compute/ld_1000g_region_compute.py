"""LD between a lead variant and other variants from 1000 Genomes phase 3 on GRCh38, for one super-population.

The CLI computes r2 (squared correlation of allele counts, as `plink --r2` does) and |D'| from a region VCF that is
fetched from the EBI 1000 Genomes site and cached, or from a region VCF the user supplies. plink is not needed;
`plink_bin` in the config uses it instead. `OnDemand1000GLDClient` (in `ondemand_client.py`) is the plink-based
client that locuscompare-region-render uses.

1000 Genomes data: open access with attribution. plink 1.9: GPL-3, called as a separate program, not bundled.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class SuperPop(str, Enum):
    """1000G Phase 3 super-populations.

    Per-study ancestry tag drives the choice. EUR is the explicit fallback
    for unspecified-ancestry studies.
    """
    EUR = "EUR"
    AFR = "AFR"
    AMR = "AMR"
    EAS = "EAS"
    SAS = "SAS"


@dataclass
class LDPair:
    """r² between the lead and one partner variant."""

    partner_variant_id: str  # chr_pos_ref_alt (matches OT join key)
    r2: float
    dprime: float | None = None  # plink also reports D'; optional


@dataclass
class LDResult:
    panel_id: str
    panel_version: str
    super_pop: SuperPop
    plink_version: str  # binary version string returned by `plink --version`
    chromosome: str
    lead_variant_id: str
    window_bp: int
    n_partners_requested: int
    n_partners_returned: int
    pairs: list[LDPair]
    fetched_at_utc: str
    notes: list[str] = field(default_factory=list)


class LDComputeError(Exception):
    """Raised when r² computation cannot proceed (plink missing, fetch fails, etc.)."""


__all__ = [
    "LDComputeError",
    "LDPair",
    "LDResult",
    "SuperPop",
]


# ---------------------------------------------------------------------------
# CLI entry point: --input <config> --output <dir> --demo.
# ---------------------------------------------------------------------------

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import zlib  # noqa: E402

# When run directly as a script, ensure the script's own directory is on
# sys.path so the sibling `ondemand_client` module resolves.
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

# Local cache for LD-compute outputs (region VCFs are cached separately by
# OnDemand1000GLDClient under ~/.clawbio/locuscompare_cache/1000g/).
DEFAULT_LD_RESULT_CACHE_DIR = Path(
    os.environ.get(
        "LD_1000G_RESULT_CACHE_DIR",
        Path.home() / ".clawbio" / "ld_1000g_region_compute_cache",
    )
).expanduser()


SKILL_VERSION = "0.2.0"
MIN_MAF = 0.01
AUTOSOMES = {str(c) for c in range(1, 23)}
_CONFIG_KEYS = {"lead", "partners", "chromosome", "window_bp", "super_pop", "plink_bin", "region_vcf", "panel_tsv"}
_PROJECT_ROOT = _SCRIPT_DIR.parent.parent


class ConfigError(ValueError):
    """The config cannot be used; the message says what to change."""


def check_config(cfg: dict, base: Path) -> dict:
    """Validate a config. Relative file paths are looked up next to the config file."""
    from vcf_ld import parse_variant

    if not isinstance(cfg, dict):
        raise ConfigError("the config must be a JSON or YAML object")
    unknown = sorted(set(cfg) - _CONFIG_KEYS)
    if unknown:
        raise ConfigError(f"unknown config key(s): {', '.join(unknown)}. Known keys: {', '.join(sorted(_CONFIG_KEYS))}")
    if not cfg.get("lead"):
        raise ConfigError("the config needs 'lead'")
    try:
        lead = parse_variant(cfg["lead"])
        raw = cfg.get("partners")
        if isinstance(raw, str):
            raise ConfigError("'partners' must be a list, or null for every variant in the window")
        partners = None if raw is None else [parse_variant(p) for p in raw]
    except ValueError as e:
        raise ConfigError(str(e)) from e
    if partners is not None:
        first = {}
        for p in partners:
            if p.key != lead.key:
                first.setdefault(p.key, p)
        partners = list(first.values())
        if not partners:
            raise ConfigError("'partners' has no variant other than the lead; give null for every variant in the window")
    chromosome = str(cfg.get("chromosome") or lead.chrom).upper().removeprefix("CHR")
    if chromosome != lead.chrom:
        raise ConfigError(f"'chromosome' is {chromosome} but the lead is on chromosome {lead.chrom}")
    if chromosome not in AUTOSOMES:
        raise ConfigError(f"chromosome {chromosome} is not supported: only autosomes 1-22")
    try:
        window = int(cfg.get("window_bp", 1_000_000))
    except (TypeError, ValueError):
        raise ConfigError(f"'window_bp' must be a whole number, got {cfg.get('window_bp')!r}") from None
    if not 2 <= window <= 10_000_000:
        raise ConfigError(f"'window_bp' is the full width around the lead and must be 2 to 10,000,000, got {window}")
    super_pop = str(cfg.get("super_pop") or "EUR").upper()
    if super_pop not in SUPER_POPS:
        raise ConfigError(f"'super_pop' must be one of {', '.join(SUPER_POPS)}, got {cfg.get('super_pop')!r}")
    files = {}
    for name in ("region_vcf", "panel_tsv"):
        if cfg.get(name):
            path = Path(cfg[name]).expanduser()
            files[name] = path if path.is_absolute() else base / path
            if not files[name].is_file():
                raise ConfigError(f"'{name}' not found: {files[name]}")
    if files and len(files) < 2:
        raise ConfigError("give both 'region_vcf' and 'panel_tsv' (columns sample, super_pop), or neither")
    if files and cfg.get("plink_bin"):
        raise ConfigError("'plink_bin' works only with the 1000 Genomes download, not with 'region_vcf'")
    if cfg.get("plink_bin") and partners is None:
        raise ConfigError("'plink_bin' needs a list of partners")
    return {"lead": lead, "partners": partners, "chromosome": chromosome, "window_bp": window, "super_pop": super_pop,
            "super_pop_given": bool(cfg.get("super_pop")), "plink_bin": cfg.get("plink_bin"), **files}


SUPER_POPS = {
    "EUR": "European", "AFR": "African", "AMR": "Admixed American", "EAS": "East Asian", "SAS": "South Asian",
}


def compute(cfg: dict) -> dict:
    """Run a checked config and return the payload that is written out."""
    import ondemand_client as oc
    from vcf_ld import ld_with_lead

    lead, partners, half = cfg["lead"], cfg["partners"], cfg["window_bp"] // 2
    start, end = max(1, lead.pos - half), lead.pos + half
    base = {
        "lead": str(lead), "chromosome": cfg["chromosome"], "window_bp": cfg["window_bp"], "window": [start, end],
        "super_pop": cfg["super_pop"], "panel_id": oc.PANEL_ID_DEFAULT, "panel_version": oc.PANEL_VERSION_DEFAULT,
        "partners_mode": "all in the window" if partners is None else "listed",
        "fetched_at_utc": oc.time.strftime("%Y-%m-%dT%H:%M:%SZ", oc.time.gmtime()),
    }
    if cfg["plink_bin"]:
        client = oc.OnDemand1000GLDClient(super_pop=cfg["super_pop"], plink_bin=cfg["plink_bin"])
        r = client.r2_with_lead(str(lead), [str(p) for p in partners], cfg["chromosome"], cfg["window_bp"])
        got = {p.partner_variant_id for p in r.pairs}
        return base | {
            "engine": f"plink ({r.plink_version})", "plink_version": r.plink_version, "n_samples": len(client._samples()),
            "lead_status": "ok" if r.pairs else "no r² from plink", "lead_maf": None,
            "pairs": [{"partner_variant_id": p.partner_variant_id, "r2": p.r2, "dprime": None, "maf": None} for p in r.pairs],
            "missing": [{"partner_variant_id": str(p), "reason": "no r² from plink"} for p in partners if str(p) not in got],
            "notes": [n for n in r.notes if not n.startswith("fetched 1000G region VCF")],
        }
    if "region_vcf" in cfg:
        vcf = cfg["region_vcf"]
        base |= {"panel_id": f"user file {vcf.name}", "panel_version": "unknown"}
        samples = _panel_samples(cfg["panel_tsv"], cfg["super_pop"])
    else:
        cache = oc.DEFAULT_CACHE_DIR.expanduser()
        samples = oc._resolve_super_pop_samples(cfg["super_pop"], cache)
        vcf = oc._fetch_region_vcf(cfg["chromosome"], start, end, cache)
    try:
        res = ld_with_lead(vcf, samples, lead, partners, start, end)
    except (OSError, EOFError, zlib.error) as e:
        raise oc.OnDemandLDError(f"cannot read {vcf}: {e!s}. If it is a cached download, delete it and run again.") from e
    return base | res | {"engine": "built-in", "plink_version": "not used", "notes": []}


def _panel_samples(path: Path, super_pop: str) -> list[str]:
    import csv
    with path.open(newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if not {"sample", "super_pop"} <= set(reader.fieldnames or []):
            raise ConfigError(f"{path.name} needs tab-separated columns 'sample' and 'super_pop'")
        samples = [r["sample"] for r in reader if r["super_pop"] == super_pop]
    if not samples:
        raise ConfigError(f"{path.name} has no {super_pop} sample")
    return samples


def add_notes(payload: dict, cfg: dict) -> None:
    """Say what a reader needs to know to use the numbers."""
    notes = payload["notes"]
    pop = payload["super_pop"]
    if not cfg["super_pop_given"]:
        notes.append("super_pop was not given, so EUR was used. LD differs between ancestries: match it to the study.")
    if pop == "AMR":
        notes.append("AMR samples are admixed; LD in another admixed cohort can differ a lot from this panel.")
    if payload["lead_status"] == "not_in_panel":
        notes.append(f"The lead {payload['lead']} is not in the panel, so no r² was computed. Check that the position is GRCh38 "
                     "and the alleles are right; if they are, pick another lead that is in the panel.")
    elif payload["lead_status"] == "monomorphic":
        notes.append(f"The lead does not vary in the {pop} samples, so r² is undefined there. This is not r² = 0.")
    elif (payload["lead_maf"] or 1) < MIN_MAF:
        notes.append(f"The lead is rare in {pop} (MAF {payload['lead_maf']:.4f}); r² with a rare variant is unstable in a panel of this size.")
    rare = sum(1 for p in payload["pairs"] if p["maf"] is not None and p["maf"] < MIN_MAF)
    if rare:
        notes.append(f"{rare} partner(s) have MAF below {MIN_MAF} in {pop}; their r² is unstable. They are kept, see the maf column.")
    if payload["missing"] and payload["lead_status"] == "ok":
        notes.append(f"{len(payload['missing'])} partner(s) have no r². They are listed with the reason; do not read them as r² = 0.")


def main(argv: list[str] | None = None) -> int:
    """Standard skill CLI. Writes <output>/{ld_pairs.tsv, manifest.yaml, report.md, reproducibility/}."""
    parser = argparse.ArgumentParser(
        prog="ld-1000g-region-compute",
        description="LD (r², D') between a lead variant and others from 1000 Genomes phase 3 GRCh38, one super-population.",
    )
    parser.add_argument("--input", type=Path, help="JSON or YAML config; see SKILL.md for the keys.")
    parser.add_argument("--output", type=Path, help="Output directory; created if missing. Required unless --list-demos.")
    parser.add_argument("--demo", nargs="?", const="__default__", default=None, metavar="NAME",
                        help="Run a bundled demo. Bare --demo runs the SORT1 locus (needs network the first time); "
                             "--demo synthetic_offline runs on made-up genotypes without network.")
    parser.add_argument("--list-demos", action="store_true", help="List the bundled demo configs.")
    parser.add_argument("--no-cache", action="store_true", help="Recompute instead of using a cached LD result.")
    args = parser.parse_args(argv)

    if args.list_demos:
        _print_available_demos()
        return 0
    if args.demo is None and args.input is None:
        parser.error("either --input <config> or --demo [NAME] or --list-demos is required")
    if args.output is None:
        parser.error("--output is required")

    from ondemand_client import OnDemandLDError
    try:
        cfg_path = _resolve_demo_path(args.demo) if args.demo is not None else args.input
        cfg = check_config(_load_config(cfg_path), cfg_path.resolve().parent)
        payload, cached = _load_or_compute(cfg, use_cache=not args.no_cache)
        add_notes(payload, cfg)
    except (OnDemandLDError, ValueError, OSError, ImportError) as e:
        print(f"error: {e}\nNo LD was computed and nothing was written.", file=sys.stderr)
        return 2

    payload |= {"n_requested": len(cfg["partners"] or []), "cache_hit": cached, "synthetic": "synthetic" in cfg_path.stem and args.demo is not None}
    args.output.mkdir(parents=True, exist_ok=True)
    _write_ld_outputs(payload, args.output)
    _write_repro(args, cfg_path, args.output)
    print(f"ld-1000g-region-compute: {len(payload['pairs'])} pairs{' (cache hit)' if cached else ''} -> {args.output / 'ld_pairs.tsv'}")
    print(f"  panel: {payload['panel_id']} ({payload['super_pop']}, n={payload['n_samples']}) | engine: {payload['engine']}")
    for n in payload["notes"]:
        print(f"  note: {n}", file=sys.stderr)
    return 0


def _load_or_compute(cfg: dict, use_cache: bool) -> tuple[dict, bool]:
    """Results are cached only for the 1000 Genomes panel; a user file can change under the same name."""
    if not use_cache or "region_vcf" in cfg:
        return compute(cfg), False
    import hashlib
    from ondemand_client import PANEL_ID_DEFAULT, PANEL_VERSION_DEFAULT
    key = json.dumps([SKILL_VERSION, PANEL_ID_DEFAULT, PANEL_VERSION_DEFAULT, str(cfg["lead"]), cfg["super_pop"], cfg["window_bp"],
                      cfg["plink_bin"], None if cfg["partners"] is None else sorted(map(str, cfg["partners"]))])
    path = DEFAULT_LD_RESULT_CACHE_DIR / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.json"
    if path.is_file():
        try:
            return json.loads(path.read_text()), True
        except ValueError:
            path.unlink()
    payload = compute(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.part")
    tmp.write_text(json.dumps(payload))
    os.replace(tmp, path)
    return payload, False


def _write_repro(args, cfg_path: Path, output: Path) -> None:
    if str(_PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(_PROJECT_ROOT))
    from clawbio.common.reproducibility import (
        ReproCommand, ReproPath, write_checksums, write_environment_yml, write_portable_commands_sh)
    output = output.resolve()
    source = ["--demo", cfg_path.stem] if args.demo is not None else ["--input", ReproPath(cfg_path.resolve())]
    write_portable_commands_sh(output, ReproCommand(
        script_path=Path("skills/ld-1000g-region-compute/ld_1000g_region_compute.py"),
        args=[*source, "--output", ReproPath(output, "output_dir")]), repo_root=_PROJECT_ROOT)
    write_environment_yml(output, env_name="clawbio-ld-1000g", pip_deps=["numpy", "pysam>=0.22", "requests>=2.28", "pyyaml>=6.0"])
    write_checksums([output / "ld_pairs.tsv"], output, anchor=output)


def _load_config(path: Path) -> dict:
    text = path.read_text()
    if path.suffix.lower() in (".yaml", ".yml"):
        import yaml as _yaml
        try:
            return _yaml.safe_load(text) or {}
        except _yaml.YAMLError as e:
            raise ConfigError(f"{path.name} is not valid YAML: {e}") from e
    if path.suffix.lower() == ".json":
        return json.loads(text)
    raise ValueError(f"unsupported config extension: {path.suffix}")


def _examples_dir() -> Path:
    return Path(__file__).resolve().parent / "examples"


def _list_demos() -> list[Path]:
    out: list[Path] = []
    for ext in ("*.json", "*.yaml", "*.yml"):
        out.extend(sorted(_examples_dir().glob(ext)))
    return out


def _resolve_demo_path(name: str) -> Path:
    examples = _examples_dir()
    if name == "__default__":
        for cand in ("default.json", "default.yaml", "default.yml", "input.json"):
            p = examples / cand
            if p.is_file():
                return p
        files = _list_demos()
        if not files:
            raise FileNotFoundError(f"no bundled demo configs found in {examples}")
        return files[0]
    for ext in (".json", ".yaml", ".yml", ""):
        p = examples / (name if ext == "" else f"{name}{ext}")
        if p.is_file():
            return p
    available = ", ".join(p.stem for p in _list_demos())
    raise FileNotFoundError(
        f"no bundled demo named {name!r} in {examples}. Available: {available}"
    )


def _print_available_demos() -> None:
    paths = _list_demos()
    if not paths:
        print(f"no bundled demos in {_examples_dir()}")
        return
    try:
        default_path = _resolve_demo_path("__default__")
    except FileNotFoundError:
        default_path = None
    print(f"Bundled demos in {_examples_dir()}:")
    for p in paths:
        marker = " (default)" if default_path is not None and p == default_path else ""
        print(f"  {p.stem}{marker}    [{p.name}]")


def _write_ld_outputs(payload: dict, output: Path) -> None:
    import yaml

    def num(x, spec=".6f"):
        return "" if x is None else format(x, spec)

    pairs = sorted(payload["pairs"], key=lambda p: -p["r2"])
    cols = ["lead_variant_id", "partner_variant_id", "r2", "dprime", "panel_id", "super_pop", "maf"]
    with (output / "ld_pairs.tsv").open("w") as f:
        f.write(f"# ld-1000g-region-compute v{SKILL_VERSION}\n# panel: {payload['panel_id']}\n"
                f"# super_pop: {payload['super_pop']}\n# plink: {payload['plink_version']}\n")
        f.write("\t".join(cols) + "\n")
        for p in pairs:
            f.write("\t".join([payload["lead"], p["partner_variant_id"], num(p["r2"]), num(p["dprime"]),
                               payload["panel_id"], payload["super_pop"], num(p["maf"])]) + "\n")

    n_asked = len(pairs) + len(payload["missing"]) if payload["lead_status"] == "ok" else (None if payload["partners_mode"] != "listed" else payload["n_requested"])
    label = f"{SUPER_POPS[payload['super_pop']]} ({payload['super_pop']}; n={payload['n_samples']})"
    manifest = {
        "skill": "ld-1000g-region-compute", "version": SKILL_VERSION, "lead": payload["lead"],
        "lead_status": payload["lead_status"], "lead_maf": payload["lead_maf"], "genome_build": "GRCh38",
        "chromosome": payload["chromosome"], "window_bp": payload["window_bp"], "window": payload["window"],
        "super_pop": payload["super_pop"], "super_pop_label": label, "n_samples": payload["n_samples"],
        "panel_id": payload["panel_id"], "panel_version": payload["panel_version"], "synthetic": payload["synthetic"],
        "engine": payload["engine"], "plink_version": payload["plink_version"],
        "partners_mode": payload["partners_mode"], "n_partners_requested": n_asked, "n_partners_returned": len(pairs),
        "missing_partners": payload["missing"], "cache_hit": payload["cache_hit"],
        "fetched_at_utc": payload["fetched_at_utc"], "outputs": {"ld_pairs_tsv": "ld_pairs.tsv"}, "notes": payload["notes"],
    }
    (output / "manifest.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True))

    lines = ["# ld-1000g-region-compute report", ""]
    if payload["synthetic"]:
        lines += ["**SYNTHETIC DATA: made-up genotypes that show how the skill works. No number here is about real people.**", ""]
    lines += [
        f"- **Lead:** `{payload['lead']}`" + (f" (MAF {payload['lead_maf']:.3f})" if payload["lead_maf"] else ""),
        f"- **Region:** chr{payload['chromosome']}:{payload['window'][0]}-{payload['window'][1]} (GRCh38)",
        f"- **Reference panel:** {payload['panel_id']}, {label}",
        f"- **Engine:** {payload['engine']}",
        f"- **Partners with r²:** {len(pairs)}" + (f" of {n_asked} ({payload['partners_mode']})" if n_asked is not None else ""), "",
    ]
    if payload["notes"]:
        lines += ["## Read this first", "", *(f"- {n}" for n in payload["notes"]), ""]
    if pairs:
        lines += [f"## Strongest LD with the lead ({min(20, len(pairs))} of {len(pairs)})", "",
                  "| Partner | r² | D' | MAF |", "|---|---|---|---|"]
        lines += [f"| {p['partner_variant_id']} | {num(p['r2'], '.3f')} | {num(p['dprime'], '.3f') or '-'} | {num(p['maf'], '.3f') or '-'} |"
                  for p in pairs[:20]] + [""]
    if payload["missing"]:
        lines += ["## Partners without r²", "", "| Partner | Reason |", "|---|---|"]
        lines += [f"| {m['partner_variant_id']} | {m['reason']} |" for m in payload["missing"][:50]]
        lines += ([f"\n{len(payload['missing']) - 50} more in manifest.yaml."] if len(payload["missing"]) > 50 else []) + [""]
    lines += ["---", "", "*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical "
              "diagnoses. Consult a healthcare professional before making any medical decisions.*"]
    (output / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
