"""LD between a lead variant and other variants, computed directly from a region VCF.

r2 is the squared Pearson correlation of allele counts (0/1/2) over samples genotyped at both variants, which is
what `plink --r2` reports. D' is Lewontin's |D'| from the phased haplotypes, and is left empty if a genotype is
unphased. Tests compare r2 with real plink 1.9 output.
"""

from __future__ import annotations

import gzip
import math
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_ID = re.compile(r"^(?:chr)?([0-9]{1,2}|X|Y|MT?)[_:\-]([0-9]+)[_:\-]([ACGT]+)[_:\-]([ACGT]+)$", re.IGNORECASE)


@dataclass(frozen=True)
class Variant:
    chrom: str
    pos: int
    ref: str
    alt: str

    @property
    def key(self) -> tuple:
        """Same for both allele orders: r2 does not depend on which allele is counted."""
        return (self.chrom, self.pos, *sorted((self.ref, self.alt)))

    def __str__(self) -> str:
        return f"{self.chrom}_{self.pos}_{self.ref}_{self.alt}"


def parse_variant(text: str) -> Variant:
    """`1_109274968_G_T`, `chr1:109274968:G:T` or `1-109274968-G-T`."""
    m = _ID.match(str(text).strip())
    if not m:
        hint = " rsIDs are not looked up here; give chromosome, GRCh38 position and alleles." if str(text).lower().startswith("rs") else ""
        raise ValueError(f"cannot read variant {text!r}: expected chr_pos_ref_alt, such as 1_109274968_G_T.{hint}")
    chrom, pos, ref, alt = m.groups()
    if ref.upper() == alt.upper():
        raise ValueError(f"variant {text!r} has the same allele twice")
    return Variant(chrom.upper(), int(pos), ref.upper(), alt.upper())


@dataclass
class _Row:
    variant: Variant
    dosage: np.ndarray            # 0/1/2, NaN where missing
    haplotypes: np.ndarray | None  # 0/1 per haplotype, None if any genotype is unphased or missing

    @property
    def maf(self) -> float:
        f = float(np.nanmean(self.dosage)) / 2 if np.isfinite(self.dosage).any() else math.nan
        return min(f, 1 - f)


def _read_rows(path: Path, samples: list[str], wanted: set[tuple] | None, start: int, end: int):
    opener = gzip.open if path.suffix == ".gz" else open
    columns: list[int] = []
    with opener(path, "rt") as fh:
        for line in fh:
            if line.startswith("##"):
                continue
            if line.startswith("#CHROM"):
                index = {name: i for i, name in enumerate(line.rstrip("\n").split("\t"))}
                columns = [index[s] for s in samples if s in index]
                if not columns:
                    raise ValueError(f"none of the panel's samples is in {path.name}")
                continue
            if not columns:
                raise ValueError(f"{path.name} has no #CHROM header line")
            head = line.split("\t", 5)
            pos = int(head[1])
            if not start <= pos <= end:
                continue
            chrom = head[0].upper().removeprefix("CHR")
            alts = head[4].upper().split(",")
            hits = [(k, v) for k, a in enumerate(alts, 1)
                    if (v := Variant(chrom, pos, head[3].upper(), a)) and (wanted is None or v.key in wanted)]
            if not hits:
                continue
            parts = line.rstrip("\n").split("\t")
            gt_at = parts[8].split(":").index("GT")
            calls = [parts[c].split(":")[gt_at] for c in columns]
            if any("|" not in g and "/" not in g for g in calls):
                raise ValueError(f"{path.name}: haploid genotype at {chrom}:{pos}; only autosomes are supported")
            phased = all("|" in g and "." not in g for g in calls)
            alleles = [re.split(r"[|/]", g) for g in calls]
            for k, variant in hits:
                hap = np.array([[math.nan if a == "." else float(a == str(k)) for a in g] for g in alleles])
                yield _Row(variant, hap.sum(axis=1), hap.ravel() if phased else None)


def _r2(a: np.ndarray, b: np.ndarray) -> float | None:
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok] - a[ok].mean() if ok.any() else a[ok], b[ok] - b[ok].mean() if ok.any() else b[ok]
    denominator = float((a * a).sum() * (b * b).sum())
    return None if denominator <= 0 else min(1.0, float((a * b).sum()) ** 2 / denominator)


def _dprime(a: np.ndarray | None, b: np.ndarray | None) -> float | None:
    if a is None or b is None:
        return None
    pa, pb = a.mean(), b.mean()
    d = float((a * b).mean() - pa * pb)
    top = min(pa * (1 - pb), (1 - pa) * pb) if d > 0 else min(pa * pb, (1 - pa) * (1 - pb))
    return None if top <= 0 else min(1.0, abs(d) / float(top))


def ld_with_lead(
    path: Path, samples: list[str], lead: Variant, partners: list[Variant] | None, start: int, end: int,
) -> dict:
    """LD of `lead` with `partners`, or with every variant in start..end if partners is None.

    Returns lead_status (ok | not_in_panel | monomorphic), lead_maf, n_samples, pairs and missing.
    Each pair keeps the caller's own id for the partner.
    """
    wanted = None if partners is None else {lead.key, *(p.key for p in partners)}
    rows: dict[tuple, _Row] = {}
    for row in _read_rows(path, samples, wanted, start, end):
        rows.setdefault(row.variant.key, row)
    lead_row = rows.get(lead.key)
    out = {"lead_status": "ok", "lead_maf": None, "n_samples": 0, "pairs": [], "missing": []}
    asked = [r.variant for k, r in rows.items() if k != lead.key] if partners is None else partners
    if lead_row is None:
        out["lead_status"] = "not_in_panel"
        return out
    out["n_samples"], out["lead_maf"] = len(lead_row.dosage), lead_row.maf
    if lead_row.maf == 0:
        out["lead_status"] = "monomorphic"
        return out
    for p in asked:
        row = rows.get(p.key)
        if row is None:
            reason = "outside the window" if not start <= p.pos <= end or p.chrom != lead.chrom else "not in the panel"
        else:
            r2 = _r2(lead_row.dosage, row.dosage)
            if r2 is not None:
                out["pairs"].append({"partner_variant_id": str(p), "r2": r2, "maf": row.maf,
                                     "dprime": _dprime(lead_row.haplotypes, row.haplotypes)})
                continue
            reason = "does not vary in this population"
        out["missing"].append({"partner_variant_id": str(p), "reason": reason})
    return out
