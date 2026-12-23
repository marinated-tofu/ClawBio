"""GWAS Catalog harmonised per-region summary-stats execution skill.

Fetches per-variant outcome-side summary statistics within a genomic window
for a given GWAS Catalog accession. Substrate for regional LocusCompare
panels and downstream coloc / fine-mapping / Mendelian randomisation.

Source layout:
- Per-study harmonised TSV.bgz at
  https://ftp.ebi.ac.uk/pub/databases/gwas/summary_statistics/<GCST_PREFIX>/<GCST>/harmonised/
  with a sibling .tbi tabix index.
- Forward-strand-aligned to GRCh38 (the harmoniser's `hm_*` columns).

We range-fetch via pysam's tabix support, which streams only the bytes
covering the requested chromosome+window. pysam is MIT-licensed and is the
bioinformatics-standard tabix client.

License: open access per Sollis 2023. Per-study attribution = the original GWAS
publication. See allowlist key `gwas_catalog_summary_stats`.

Two file layouts exist. Files harmonised before April 2023 carry `hm_*` columns next to
the author's own columns; later files (GWAS-SSF) have `chromosome`, `base_pair_location`,
`effect_allele`, `other_allele`, `beta`, ... already harmonised, plus `hm_code`. We emit
`variant_id` in `chr_pos_ref_alt` form with the other allele as ref and the effect allele
as alt; downstream renderers join on this id.
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import math
import os
import re
import sys
import tempfile
import time
import zlib
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Iterator

import requests

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from clawbio.common.reproducibility import (  # noqa: E402
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
)

SKILL_VERSION = "0.3.0"

DEFAULT_FTP_BASE = "https://ftp.ebi.ac.uk/pub/databases/gwas/summary_statistics"
DEFAULT_TIMEOUT_S = 120.0


@dataclass
class GWASCatalogRelease:
    """Records the GWAS Catalog mirror release pinned per fetch (for the manifest)."""

    accession: str
    harmonised_url: str
    fetched_at_utc: str
    harmoniser_version: str | None = None  # if discoverable from sibling metadata


@dataclass
class RegionVariant:
    """One harmonised variant row, GRCh38 ALT-effect convention (matches OT)."""

    variant_id: str  # chr_pos_ref_alt (matches OT join key)
    chromosome: str
    position: int
    ref: str  # = hm_other_allele
    alt: str  # = hm_effect_allele
    beta: float | None
    se: float | None
    p_value: float | None
    odds_ratio: float | None
    effect_allele_frequency: float | None
    # Odds-ratio 95% CI bounds, present for binary-trait studies that publish them.
    # Passed through as published so a consumer can derive beta = ln(OR) and a
    # CI-based SE; the fetcher does not derive them itself.
    ci_lower: float | None = None
    ci_upper: float | None = None
    # -log10(P). Kept beside p_value because a P below about 1e-308 is 0.0 as a float.
    neg_log10_p: float | None = None
    rsid: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class RegionResult:
    accession: str
    chromosome: str
    region_start_bp: int
    region_end_bp: int
    n_variants: int
    variants: list[RegionVariant]
    release: GWASCatalogRelease
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "accession": self.accession,
            "chromosome": self.chromosome,
            "region_start_bp": self.region_start_bp,
            "region_end_bp": self.region_end_bp,
            "n_variants": self.n_variants,
            "variants": [asdict(v) for v in self.variants],
            "release": asdict(self.release),
            "notes": list(self.notes),
        }


class GWASCatalogFetchError(Exception):
    """Raised when the harmonised file cannot be fetched or parsed."""


_GCST_RE = re.compile(r"^GCST\d+$")


def gcst_url_base(accession: str, ftp_base: str = DEFAULT_FTP_BASE) -> str:
    """Compute the harmonised dir URL.

    GWAS Catalog organises by GCST prefix bucket of 1000:
    GCST90475990 → GCST90475001-GCST90476000/GCST90475990/harmonised/
    """
    if not _GCST_RE.fullmatch(accession):
        raise ValueError(f"invalid GCST accession (expected ^GCST\\d+$): {accession}")
    digits = accession[4:]
    if not digits:
        raise ValueError(f"unparseable GCST accession: {accession}")
    n = int(digits)
    bucket_lo = ((n - 1) // 1000) * 1000 + 1
    bucket_hi = bucket_lo + 999
    bucket = f"GCST{bucket_lo:>06d}-GCST{bucket_hi:>06d}".replace(" ", "0")
    return f"{ftp_base.rstrip('/')}/{bucket}/{accession}/harmonised"


def harmonised_file_url(
    accession: str,
    ftp_base: str = DEFAULT_FTP_BASE,
    session: requests.Session | None = None,
    timeout_s: float = 30.0,
) -> str:
    """Resolve the harmonised TSV URL for a GCST accession.

    GWAS Catalog uses two file-naming conventions for harmonised files:
      1. Simple: `<GCST>.h.tsv.gz`
      2. Prefixed: `<PMID>-<GCST>-<EFO_id>.h.tsv.gz`
    Try the simple form first via HEAD; fall back to listing the directory
    and picking the first `*.h.tsv.gz` file.
    """
    base = gcst_url_base(accession, ftp_base=ftp_base)
    sess = session or requests.Session()
    simple = f"{base}/{accession}.h.tsv.gz"
    try:
        r = sess.head(simple, timeout=timeout_s, allow_redirects=True)
        if r.status_code == 200:
            return simple
    except requests.RequestException:
        pass
    # Fallback: list the harmonised/ directory and find any .h.tsv.gz file.
    try:
        r = sess.get(f"{base}/", timeout=timeout_s)
        if r.status_code == 200:
            names = {m.rsplit("/", 1)[-1] for m in re.findall(r'href="([^"]+\.h\.tsv\.gz)"', r.text)}
            matches = sorted(n for n in names if re.search(rf"(?<![A-Z0-9]){accession}(?!\d)", n))
            if len(matches) > 1:
                raise GWASCatalogFetchError(
                    f"{accession} has several harmonised files ({', '.join(matches)}); download the right one and "
                    "give it as 'harmonised_file'"
                )
            if matches:
                return f"{base}/{matches[0]}"
    except requests.RequestException as e:
        raise GWASCatalogFetchError(
            f"could not list harmonised dir for {accession}: {e!s}"
        ) from e
    raise GWASCatalogFetchError(
        f"no harmonised .h.tsv.gz found in {base}/ for accession {accession}"
    )


@contextmanager
def _in_temp_dir() -> Iterator[None]:
    """htslib saves a remote file's index in the working directory, and reuses one it finds there. Open remote files
    from a throwaway directory, so that nothing is left in the user's folder and no stale index is read."""
    before = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            yield
        finally:
            os.chdir(before)


class GWASCatalogClient:
    """Range-fetcher for GWAS Catalog harmonised summary stats.

    Uses pysam.TabixFile when available for efficient remote range queries.
    Falls back to streaming the full file (slower) when tabix index is unavailable.
    """

    def __init__(
        self,
        ftp_base: str = DEFAULT_FTP_BASE,
        timeout_s: float = DEFAULT_TIMEOUT_S,
        session: requests.Session | None = None,
    ) -> None:
        self.ftp_base = ftp_base.rstrip("/")
        self.timeout_s = timeout_s
        self.session = session or requests.Session()

    def fetch_region(
        self,
        accession: str,
        chromosome: str,
        start_bp: int,
        end_bp: int,
    ) -> RegionResult:
        """Range-fetch the harmonised file for a genomic window."""
        url = harmonised_file_url(accession, ftp_base=self.ftp_base,
                                  session=self.session, timeout_s=self.timeout_s)
        notes: list[str] = []
        rows = self._tabix_fetch_rows(url, chromosome, start_bp, end_bp, notes)
        variants = _normalise_rows(rows, notes)
        release = GWASCatalogRelease(
            accession=accession,
            harmonised_url=url,
            fetched_at_utc=_now_utc(),
        )
        return RegionResult(
            accession=accession,
            chromosome=chromosome,
            region_start_bp=start_bp,
            region_end_bp=end_bp,
            n_variants=len(variants),
            variants=variants,
            release=release,
            notes=notes,
        )

    def _tabix_fetch_rows(
        self,
        url: str,
        chromosome: str,
        start_bp: int,
        end_bp: int,
        notes: list[str],
    ) -> list[dict[str, Any]]:
        """Tabix range fetch via pysam. Header columns come from the first row
        of the bgzipped file via HTTP range request (the GWAS-SSF v1.0 format
        does not prefix the column-name line with `#`, so tabix's `.header`
        attribute is empty for these files).
        """
        try:
            import pysam  # noqa: F401  imported lazily
        except ImportError as e:
            raise GWASCatalogFetchError(
                "pysam is required for tabix range fetches; install via `pip install pysam`"
            ) from e
        from pysam import TabixFile  # local import keeps top-level cheap

        try:
            with _in_temp_dir():
                tbx = TabixFile(url)
        except (OSError, ValueError) as e:
            raise GWASCatalogFetchError(
                f"could not open tabix index for {url}: {e!s}"
            ) from e

        try:
            header_cols = _header_columns(list(tbx.header))
            if not header_cols:
                header_cols = _fetch_header_via_http(url, self.session, self.timeout_s)
            rows = None
            for name in _contig_names(chromosome):
                try:
                    rows = list(tbx.fetch(name, max(0, start_bp - 1), end_bp))
                    break
                except ValueError:
                    continue  # this index names the chromosome another way
                except OSError as e:
                    raise GWASCatalogFetchError(f"reading {url} failed: {e!s}") from e
            if rows is None:
                raise GWASCatalogFetchError(
                    f"chromosome {chromosome} is not in {url}. The study may not have tested it."
                )
            parsed = []
            for row_str in rows:
                fields = row_str.split("\t")
                if len(fields) != len(header_cols):
                    notes.append(
                        f"row column count {len(fields)} != header {len(header_cols)}; skipping"
                    )
                    continue
                parsed.append(dict(zip(header_cols, fields)))
            return parsed
        finally:
            tbx.close()


_SEX_NAMES = {"X": "23", "Y": "24", "MT": "25"}


def _bare_chrom(chromosome: str) -> str:
    """`chr1` -> `1`, `chrX` or `23` -> `X`. GWAS-SSF numbers X, Y and MT as 23, 24 and 25."""
    c = str(chromosome).strip().upper().removeprefix("CHR")
    c = "MT" if c == "M" else c
    return {v: k for k, v in _SEX_NAMES.items()}.get(c, c)


def _contig_names(chromosome: str) -> list[str]:
    bare = _bare_chrom(chromosome)
    names = [bare] + ([_SEX_NAMES[bare]] if bare in _SEX_NAMES else [])
    return names + [f"chr{n}" for n in names]


def fetch_region_from_file(path: Path, accession: str, chromosome: str, start_bp: int, end_bp: int) -> "RegionResult":
    """Read the region from a harmonised file already on disk (plain or gzipped; no index needed)."""
    want = _bare_chrom(chromosome)
    notes: list[str] = []
    rows: list[dict[str, Any]] = []
    try:
        with (gzip.open(path, "rt") if path.suffix in {".gz", ".bgz"} else open(path)) as fh:
            header = fh.readline().rstrip("\r\n").lstrip("#").split("\t")
            if not ({"hm_chrom", "hm_pos", "hm_effect_allele"} <= set(header)
                    or {"chromosome", "base_pair_location", "effect_allele", "other_allele"} <= set(header)):
                raise GWASCatalogFetchError(f"{path.name} does not have the columns of a GWAS Catalog harmonised file")
            if "hm_pos" not in header and "hm_code" not in header:
                raise GWASCatalogFetchError(
                    f"{path.name} has no hm_code or hm_* column, so it is not a harmonised file; its positions and "
                    "alleles may be on another build or strand. Use the file from the study's harmonised/ folder."
                )
            chrom_col, pos_col = ("hm_chrom", "hm_pos") if "hm_pos" in header else ("chromosome", "base_pair_location")
            for line in fh:
                fields = line.rstrip("\r\n").split("\t")
                if len(fields) != len(header):
                    notes.append(f"row column count {len(fields)} != header {len(header)}; skipping")
                    continue
                row = dict(zip(header, fields))
                pos = _maybe_int(row[pos_col])
                if pos is not None and start_bp <= pos <= end_bp and _bare_chrom(row[chrom_col]) == want:
                    rows.append(row)
    except (OSError, EOFError, zlib.error, UnicodeDecodeError) as e:
        raise GWASCatalogFetchError(f"cannot read {path}: {e!s}") from e
    variants = _normalise_rows(rows, notes)
    return RegionResult(
        accession=accession, chromosome=chromosome, region_start_bp=start_bp, region_end_bp=end_bp,
        n_variants=len(variants), variants=variants, notes=notes,
        release=GWASCatalogRelease(accession=accession, harmonised_url=f"local file {path.name}", fetched_at_utc=_now_utc()),
    )


def _normalise_rows(rows: list[dict[str, Any]], notes: list[str]) -> list[RegionVariant]:
    """Normalise rows and note what was left out or needs care."""
    variants = [v for v in map(_normalise_row, rows) if v is not None]
    if len(variants) < len(rows):
        notes.append(f"{len(rows) - len(variants)} row(s) left out: no harmonised position or alleles.")
    codes = [str(r.get("hm_code", "")).strip() for r in rows]
    palindromic = sum(c in {"5", "6"} for c in codes)
    if palindromic:
        notes.append(f"{palindromic} palindromic variant(s) (A/T or C/G) were aligned by assuming the forward strand (hm_code 5 or 6).")
    unaligned = sum(c in {"14", "15", "16", "17", "18"} for c in codes)
    if unaligned:
        notes.append(f"{unaligned} variant(s) could not be aligned to the reference by the GWAS Catalog (hm_code 14 or higher); "
                     "they are left out because the effect direction is not certain.")
        bad = {id(r) for r, c in zip(rows, codes) if c in {"14", "15", "16", "17", "18"}}
        variants = [v for v in map(_normalise_row, (r for r in rows if id(r) not in bad)) if v is not None]
    return variants


def _fetch_header_via_http(url: str, session: requests.Session, timeout_s: float) -> list[str]:
    """Fetch the first ~16 KB of a bgzipped harmonised file via HTTP Range,
    decompress just enough to read line 1, and return its tab-split tokens.

    Used when pysam's tabix `.header` is empty (the GWAS-SSF v1.0 format
    does not `#`-prefix the column-name line).
    """
    headers = {"Range": "bytes=0-32767"}
    resp = session.get(url, headers=headers, timeout=timeout_s)
    if resp.status_code not in (200, 206):
        raise GWASCatalogFetchError(
            f"could not fetch column-name row from {url}: HTTP {resp.status_code}"
        )
    raw = resp.content
    # bgzip is gzip-format-compatible, so streaming gzip decompression of the
    # leading bytes works.
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
            first_line = gz.readline().decode("utf-8", errors="replace").rstrip("\r\n")
    except (OSError, EOFError) as e:
        raise GWASCatalogFetchError(
            f"could not decompress leading bytes of {url}: {e!s}"
        ) from e
    if not first_line:
        raise GWASCatalogFetchError(f"first line of {url} is empty")
    cols = [c.lstrip("#") for c in first_line.split("\t")]
    return cols


def _header_columns(header_lines: list[str]) -> list[str]:
    """The harmonised TSV header is the last `#`-or-tab-stripped line of the
    file's preamble. Most files put it at line 1 with no `#` prefix.
    """
    if not header_lines:
        return []
    last = header_lines[-1]
    if last.startswith("#"):
        last = last[1:]
    return last.split("\t")


def _normalise_row(row: dict[str, Any]) -> RegionVariant | None:
    """Convert one harmonised TSV row to RegionVariant.

    Schema reference: GWAS Catalog harmonised columns include
        hm_variant_id, hm_chrom, hm_pos, hm_other_allele, hm_effect_allele,
        hm_beta, hm_odds_ratio, standard_error, p_value, hm_effect_allele_frequency
        (+ the optional ci_lower / ci_upper of an odds-ratio study)
    Returns None if essentials are missing.

    The parse is faithful: a binary-trait study's `odds_ratio` and its
    `ci_lower` / `ci_upper` are passed through as their own fields, and no
    `beta` is synthesised that the source did not report. Deriving log(OR) is
    left to the consumer.
    """
    # In the older layout the plain columns are the author's own (another build or the other
    # effect allele), so a blank hm_ value must stay blank, never borrow the plain column.
    old = "hm_effect_allele" in row

    def pick(hm: str, plain: str) -> str:
        value = row.get(hm) if old else (row.get(hm) or row.get(plain))
        return "" if value is None or value in _MISSING else str(value)

    chrom = _bare_chrom(pick("hm_chrom", "chromosome"))
    pos = _maybe_int(pick("hm_pos", "base_pair_location"))
    ref = pick("hm_other_allele", "other_allele").upper()
    alt = pick("hm_effect_allele", "effect_allele").upper()
    if not (chrom and pos and ref and alt):
        return None
    variant_id = pick("hm_variant_id", "") or f"{chrom}_{pos}_{ref}_{alt}"
    p_value, neg_log10_p = _p_value(row)
    return RegionVariant(
        variant_id=str(variant_id),
        chromosome=chrom,
        position=int(pos),
        ref=ref,
        alt=alt,
        beta=_maybe_float(pick("hm_beta", "beta")),
        se=_maybe_float(row.get("standard_error") or row.get("se")),
        p_value=p_value,
        neg_log10_p=neg_log10_p,
        rsid=pick("hm_rsid", "rsid") or None,
        odds_ratio=_maybe_float(pick("hm_odds_ratio", "odds_ratio")),
        ci_lower=_maybe_float(pick("hm_ci_lower", "ci_lower")),
        ci_upper=_maybe_float(pick("hm_ci_upper", "ci_upper")),
        effect_allele_frequency=_maybe_float(pick("hm_effect_allele_frequency", "effect_allele_frequency")),
        raw=dict(row),
    )


_MISSING = {"", "NA", "#NA", "NaN", "nan", "None"}


def _p_value(row: dict[str, Any]) -> tuple[float | None, float | None]:
    """(P, -log10 P). GWAS-SSF allows a neg_log_10_p_value column in place of p_value."""
    nlp = _maybe_float(row.get("neg_log_10_p_value"))
    if nlp is not None and nlp >= 0:
        return 10.0 ** -nlp, nlp
    text = str(row.get("p_value") or row.get("pvalue") or "").strip()
    try:
        p = Decimal(text)
    except InvalidOperation:
        return None, None
    if not p.is_finite() or not 0 <= p <= 1:
        return None, None
    return float(p), None if p == 0 else max(0.0, -float(p.log10()))


def p_text(v: RegionVariant) -> str:
    """P for the TSV: exact below the float range (4.2e-512), empty when missing."""
    if v.p_value is None:
        return ""
    if v.p_value > 1e-300 or v.neg_log10_p is None:
        return f"{v.p_value:.6g}"
    exponent = math.floor(-v.neg_log10_p)
    return f"{10 ** (-v.neg_log10_p - exponent):.4g}e{exponent}"


def _maybe_float(v: Any) -> float | None:
    if v is None or v in _MISSING:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _maybe_int(v: Any) -> int | None:
    if v is None or v in _MISSING:
        return None
    try:
        return int(float(v))
    except (TypeError, ValueError, OverflowError):
        return None


def _now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# Local cache — mirrors ClawBio variant-annotation convention.
DEFAULT_CACHE_DIR = Path(
    os.environ.get(
        "GWAS_CATALOG_CACHE_DIR",
        Path.home() / ".clawbio" / "gwas_catalog_region_fetch_cache",
    )
).expanduser()


_CONFIG_KEYS = {"accession", "chromosome", "start_bp", "end_bp", "harmonised_file", "_description"}


def check_config(cfg: Any, base: Path) -> dict:
    """Validate a config. A relative `harmonised_file` is looked up next to the config file."""
    if not isinstance(cfg, dict):
        raise ValueError("the config must be a JSON or YAML object")
    missing = [k for k in ("accession", "chromosome", "start_bp", "end_bp") if cfg.get(k) in (None, "")]
    if missing:
        raise ValueError(f"the config needs {', '.join(missing)}")
    unknown = sorted(set(cfg) - _CONFIG_KEYS)
    if unknown:
        raise ValueError(f"unknown config key(s): {', '.join(unknown)}")
    if not _GCST_RE.fullmatch(str(cfg["accession"])):
        raise ValueError(f"accession must look like GCST90269602, got {cfg['accession']!r}")
    chrom = _bare_chrom(cfg["chromosome"])
    if chrom not in {str(c) for c in range(1, 23)} | set(_SEX_NAMES):
        raise ValueError(f"chromosome must be 1-22, X, Y or MT, got {cfg['chromosome']!r}")
    try:
        start, end = int(cfg["start_bp"]), int(cfg["end_bp"])
    except (TypeError, ValueError):
        raise ValueError("start_bp and end_bp must be whole numbers without commas or units") from None
    if not 1 <= start <= end:
        raise ValueError(f"start_bp must be at least 1 and not above end_bp, got {start}-{end}")
    if end - start > 20_000_000:
        raise ValueError("the region is wider than 20 Mb; download the whole harmonised file instead")
    out = {"accession": cfg["accession"], "chromosome": chrom, "start_bp": start, "end_bp": end}
    if cfg.get("harmonised_file"):
        path = Path(cfg["harmonised_file"]).expanduser()
        out["harmonised_file"] = path if path.is_absolute() else base / path
        if not out["harmonised_file"].is_file():
            raise ValueError(f"harmonised_file not found: {out['harmonised_file']}")
    return out


def main(argv: list[str] | None = None) -> int:
    """Standard skill CLI: --input <config> --output <dir> --demo.

    Config schema (JSON or YAML):
        accession: GCST90269602
        chromosome: "1"
        start_bp: 108774968
        end_bp: 109774968
        harmonised_file: GCST90269602.h.tsv.gz   # optional: a copy on disk, no network

    Writes <output>/{variants.tsv, manifest.yaml, report.md, reproducibility/}.
    """
    parser = argparse.ArgumentParser(
        prog="gwas-catalog-region-fetch",
        description="Fetch a region of harmonised GWAS summary statistics from the NHGRI-EBI GWAS Catalog, or from a downloaded file.",
    )
    parser.add_argument("--input", type=Path, help="JSON or YAML config; see SKILL.md for the keys.")
    parser.add_argument("--output", type=Path,
                        help="Output directory; created if missing. Required unless --list-demos.")
    parser.add_argument("--demo", nargs="?", const="__default__", default=None,
                        metavar="NAME",
                        help="Run a bundled demo. Bare --demo runs the SORT1 locus (needs network); "
                             "--demo synthetic_offline reads a made-up file. See --list-demos.")
    parser.add_argument("--list-demos", action="store_true",
                        help="List bundled demo configs in this skill's examples/ directory.")
    parser.add_argument("--no-cache", action="store_true",
                        help="Bypass the local cache; always fetch fresh from FTP.")
    args = parser.parse_args(argv)

    if args.list_demos:
        _print_available_demos()
        return 0
    if args.demo is None and args.input is None:
        parser.error("either --input <config> or --demo [NAME] or --list-demos is required")
    if args.output is None:
        parser.error("--output is required")

    try:
        cfg_path = _resolve_demo_path(args.demo) if args.demo is not None else args.input
        cfg = check_config(_load_config(cfg_path), cfg_path.resolve().parent)
        if "harmonised_file" in cfg:
            result = fetch_region_from_file(cfg["harmonised_file"], cfg["accession"], cfg["chromosome"], cfg["start_bp"], cfg["end_bp"])
        else:
            result = _fetch_with_cache(client=GWASCatalogClient(), cfg=cfg, cache_dir=None if args.no_cache else DEFAULT_CACHE_DIR)
    except (GWASCatalogFetchError, ValueError, OSError) as e:
        print(f"error: {e}\nNo summary statistics were retrieved and nothing was written.", file=sys.stderr)
        return 2

    synthetic = args.demo is not None and "synthetic" in cfg_path.stem
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    _write_canonical_tsv(result, output / "variants.tsv")
    manifest, report = _describe(result, cfg, synthetic)
    try:
        import yaml as _yaml
        manifest_path = output / "manifest.yaml"
        manifest_path.write_text(_yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True))
    except ImportError:
        manifest_path = output / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, default=str))
    (output / "report.md").write_text(report)

    source = ["--demo", cfg_path.stem] if args.demo is not None else ["--input", ReproPath(cfg_path.resolve())]
    write_portable_commands_sh(output, ReproCommand(
        script_path=Path("skills/gwas-catalog-region-fetch/gwas_catalog_region_fetch.py"),
        args=[*source, *(["--no-cache"] if args.no_cache else []), "--output", ReproPath(output, "output_dir")],
    ), repo_root=_PROJECT_ROOT)
    env_path = write_environment_yml(
        output, "clawbio-gwas-catalog-region-fetch",
        pip_deps=["pysam>=0.22", "requests>=2.28", "pyyaml"],
    )
    write_checksums([output / "report.md", output / "variants.tsv", manifest_path, env_path], output, anchor=output)

    print(f"gwas-catalog-region-fetch: {result.n_variants} variants -> {args.output / 'variants.tsv'}")
    print(f"  source: {result.release.harmonised_url}")
    for n in manifest["notes"]:
        print(f"  note: {n}", file=sys.stderr)
    return 0


def _describe(result: RegionResult, cfg: dict, synthetic: bool) -> tuple[dict, str]:
    """The manifest and the text of report.md."""
    vs = result.variants
    n_beta, n_or, n_p = (sum(getattr(v, a) is not None for v in vs) for a in ("beta", "odds_ratio", "p_value"))
    notes = _count_repeats(result.notes)
    if not vs:
        notes.insert(0, "The file has no variant in this region. That is not evidence of no association: check the positions (GRCh38) "
                        "and whether the study covers the region.")
    elif not n_beta and n_or:
        notes.append("The study reports odds ratios and no beta. beta and se are left empty; ln(OR) is the log-odds effect.")
    elif not n_beta:
        notes.append("The study reports neither beta nor odds ratio in this region, only P-values.")
    if vs and n_p < len(vs):
        notes.append(f"{len(vs) - n_p} variant(s) have no usable P-value.")
    zero = sum(v.p_value == 0 and v.neg_log10_p is None for v in vs)
    if zero:
        notes.append(f"{zero} variant(s) have P written as 0 in the source, which means below its printing limit.")
    ranked = sorted((v for v in vs if v.p_value is not None),
                    key=lambda v: (v.p_value == 0 and v.neg_log10_p is None, v.neg_log10_p or 0.0), reverse=True)
    lead = ranked[0] if ranked else None

    def effect(v: RegionVariant) -> str:
        if v.beta is not None:
            return f"{v.beta:.4g}" + ("" if v.se is None else f" ({v.se:.3g})")
        return "-" if v.odds_ratio is None else f"OR {v.odds_ratio:.4g}"

    manifest = {
        "skill": "gwas-catalog-region-fetch",
        "version": SKILL_VERSION,
        "accession": cfg["accession"],
        "synthetic": synthetic,
        "genome_build": "GRCh38",
        "region": {"chromosome": cfg["chromosome"], "start_bp": cfg["start_bp"], "end_bp": cfg["end_bp"]},
        "n_variants": result.n_variants,
        "effect_allele": "allele_b (alt)",
        "effect_measure": "beta" if n_beta else "odds_ratio" if n_or else None,
        "smallest_p": None if lead is None else {"variant_id": lead.variant_id, "rsid": lead.rsid, "p": p_text(lead)},
        "release": asdict(result.release),
        "outputs": {"variants_tsv": "variants.tsv"},
        "notes": notes,
    }
    lines = ["# gwas-catalog-region-fetch report", ""]
    if synthetic:
        lines += ["**SYNTHETIC DATA: a made-up file that shows how the skill works. No number here is from a real study.**", ""]
    lines += [
        f"- **Study accession:** `{cfg['accession']}`",
        f"- **Region:** chr{cfg['chromosome']}:{cfg['start_bp']:,}-{cfg['end_bp']:,} (GRCh38)",
        f"- **Variants returned:** {result.n_variants}",
        f"- **Source:** {result.release.harmonised_url}",
        f"- **Retrieved:** {result.release.fetched_at_utc}",
        "- **Output TSV:** variants.tsv (effects are for allele_b)", "",
    ]
    if notes:
        lines += ["## Read this first", "", *(f"- {n}" for n in notes), ""]
    if ranked:
        lines += ["## Smallest P-values in the region", "", "| Variant | rsID | Effect allele | EAF | Effect (SE) | P |", "|---|---|---|---|---|---|"]
        lines += [f"| {v.variant_id} | {v.rsid or '-'} | {v.alt} | "
                  f"{'-' if v.effect_allele_frequency is None else format(v.effect_allele_frequency, '.3f')} | {effect(v)} | {p_text(v)} |"
                  for v in ranked[:10]] + [""]
    lines += ["Trait, ancestry and sample size are not in this file. Look them up under the accession before describing the study.", "",
              "---", "", "*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical "
              "diagnoses. Consult a healthcare professional before making any medical decisions.*"]
    return manifest, "\n".join(lines) + "\n"


def _count_repeats(notes: list[str]) -> list[str]:
    counts: dict[str, int] = {}
    for n in notes:
        counts[n] = counts.get(n, 0) + 1
    return [n if c == 1 else f"{n} ({c} times)" for n, c in counts.items()]


def _load_config(path: Path) -> dict:
    text = path.read_text()
    if path.suffix.lower() in (".yaml", ".yml"):
        import yaml as _yaml
        try:
            return _yaml.safe_load(text) or {}
        except _yaml.YAMLError as e:
            raise ValueError(f"{path.name} is not valid YAML: {e}") from e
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


# Bumped when the cached row shape changes, so an entry written by an earlier
# version (for example one without the odds-ratio CI bounds) is never served.
_CACHE_SCHEMA = "v3"


def _cache_key(cfg: dict) -> str:
    chrom = _bare_chrom(cfg["chromosome"])
    return (
        f"{cfg['accession']}__chr{chrom}_{int(cfg['start_bp'])}_{int(cfg['end_bp'])}"
        f"__{_CACHE_SCHEMA}.json"
    )


def _fetch_with_cache(*, client, cfg: dict, cache_dir: Path | None) -> "RegionResult":
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path = cache_dir / _cache_key(cfg)
        if cache_path.is_file():
            try:
                return _region_result_from_cache(json.loads(cache_path.read_text()))
            except (ValueError, KeyError):
                cache_path.unlink()  # damaged entry: fetch again
    result = client.fetch_region(
        accession=cfg["accession"],
        chromosome=str(cfg["chromosome"]),
        start_bp=int(cfg["start_bp"]),
        end_bp=int(cfg["end_bp"]),
    )
    if cache_dir is not None:
        cache_path = cache_dir / _cache_key(cfg)
        tmp = cache_path.with_name(f"{cache_path.name}.{os.getpid()}.part")
        tmp.write_text(json.dumps(result.to_dict(), default=str))
        os.replace(tmp, cache_path)
    return result


def _region_result_from_cache(d: dict) -> "RegionResult":
    rel = d.get("release") or {}
    release = GWASCatalogRelease(
        accession=rel.get("accession", d["accession"]),
        harmonised_url=rel.get("harmonised_url", ""),
        fetched_at_utc=rel.get("fetched_at_utc", ""),
        harmoniser_version=rel.get("harmoniser_version"),
    )
    variants = [
        RegionVariant(
            variant_id=v["variant_id"], chromosome=v["chromosome"], position=int(v["position"]),
            ref=v["ref"], alt=v["alt"],
            beta=v.get("beta"), se=v.get("se"), p_value=v.get("p_value"),
            odds_ratio=v.get("odds_ratio"),
            ci_lower=v.get("ci_lower"), ci_upper=v.get("ci_upper"),
            effect_allele_frequency=v.get("effect_allele_frequency"),
            neg_log10_p=v.get("neg_log10_p"), rsid=v.get("rsid"),
            raw=v.get("raw") or {},
        ) for v in d.get("variants", [])
    ]
    return RegionResult(
        accession=d["accession"], chromosome=d["chromosome"],
        region_start_bp=int(d["region_start_bp"]), region_end_bp=int(d["region_end_bp"]),
        release=release, n_variants=int(d["n_variants"]),
        variants=variants, notes=list(d.get("notes") or []),
    )


def _write_canonical_tsv(result, tsv_path: Path) -> None:
    """Emit the canonical sumstats-slice TSV (variant_id, chromosome,
    position_bp, allele_a, allele_b, beta, se, p, eaf, odds_ratio, ci_lower,
    ci_upper, study_id) for downstream coloc / fine-mapping / regional plotting
    tools. The odds ratio and its CI ride along so a study that reports only an
    odds ratio keeps its effect sizes when this file is the consumer's input."""
    cols = ["variant_id", "chromosome", "position_bp",
            "allele_a", "allele_b", "beta", "se", "p", "eaf",
            "odds_ratio", "ci_lower", "ci_upper", "study_id"]
    with tsv_path.open("w") as f:
        f.write("# locuscompare-schema-version: 1.0\n")
        f.write("# source: gwas_catalog\n")
        f.write(f"# accession: {result.accession}\n")
        f.write("\t".join(cols) + "\n")
        for v in result.variants:
            row = [
                v.variant_id, v.chromosome, str(v.position),
                v.ref, v.alt,
                "" if v.beta is None else f"{v.beta:.6g}",
                "" if v.se is None else f"{v.se:.6g}",
                p_text(v),
                "" if v.effect_allele_frequency is None else f"{v.effect_allele_frequency:.6g}",
                # repr precision: ln(OR) of an OR near 1 is sensitive to rounding, and
                # the file path should derive the same beta the live path does. The CI
                # is written only beside an odds ratio, where it bounds that ratio.
                "" if v.odds_ratio is None else repr(v.odds_ratio),
                "" if v.odds_ratio is None or v.ci_lower is None else repr(v.ci_lower),
                "" if v.odds_ratio is None or v.ci_upper is None else repr(v.ci_upper),
                result.accession,
            ]
            f.write("\t".join(row) + "\n")


if __name__ == "__main__":
    sys.exit(main())
