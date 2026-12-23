"""End-to-end known answers for claw-amplicon-qc.

Every read pair is built here with a known fate, so expected counts and sequences follow from the
construction. Primers: 515F (Parada) and 806R (Apprill), as in the Earth Microbiome Project 16S
protocol. Needs Rscript with dada2, cutadapt and seqkit; skipped where they are missing.
"""
from __future__ import annotations

import gzip
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "amplicon_qc.R"
FWD, REV = "GTGYCAGCMGCCGCGGTAA", "GGACTACNVGGGTWTCTAAT"
IUPAC = {"A": "A", "C": "C", "G": "G", "T": "T", "Y": "CT", "M": "AC", "W": "AT", "V": "ACG", "N": "ACGT"}
RC = str.maketrans("ACGT", "TGCA")


def _tools_ready() -> bool:
    if not all(shutil.which(t) for t in ("Rscript", "cutadapt", "seqkit")):
        return False
    check = 'q(status = !all(sapply(c("dada2","ShortRead","optparse","jsonlite"), requireNamespace, quietly = TRUE)))'
    return subprocess.run(["Rscript", "-e", check], capture_output=True).returncode == 0


pytestmark = [pytest.mark.slow, pytest.mark.skipif(not _tools_ready(), reason="needs Rscript + dada2, cutadapt, seqkit")]


class Reads:
    """Read pairs with a known fate."""

    def __init__(self, seed=1):
        self.r = random.Random(seed)

    def bases(self, n):
        return "".join(self.r.choice("ACGT") for _ in range(n))

    def primer(self, p):
        return "".join(self.r.choice(IUPAC[b]) for b in p)

    def good(self, n, length=230):
        return [(self.primer(FWD) + self.bases(length), self.primer(REV) + self.bases(length)) for _ in range(n)]

    def with_n(self, n):
        return [(a[:100] + "N" + a[101:], b) for a, b in self.good(n)]

    def no_primer(self, n):
        return [(self.bases(250), self.bases(250)) for _ in range(n)]


def write(folder: Path, sample: str, pairs, suffix=".fastq.gz"):
    folder.mkdir(exist_ok=True)
    for k in (0, 1):
        text = "".join(f"@{sample}:{i} {k + 1}\n{p[k]}\n+\n{'I' * len(p[k])}\n" for i, p in enumerate(pairs))
        path = folder / f"{sample}_R{k + 1}_001{suffix}"
        path.write_bytes(gzip.compress(text.encode()) if suffix.endswith("gz") else text.encode())


def run(raw: Path, out: Path, *extra):
    done = subprocess.run(
        ["Rscript", str(SCRIPT), "--raw", str(raw), "--output", str(out), "--fwd-primer", FWD, "--rev-primer", REV,
         "--min-length", "200", *extra], capture_output=True, text=True, timeout=300)
    path = out / "qc_summary.json"
    return done, {s["sample"]: s for s in json.loads(path.read_text())["samples"]} if path.exists() else {}


def trimmed(out: Path, name: str):
    return gzip.decompress((out / "cutadapt_trimmed" / name).read_bytes()).decode().splitlines()[1::4]


def test_every_read_pair_meets_its_known_fate(tmp_path):
    """1,680 pairs: 100 with an N, 50 without primers, 30 too short, 1,500 good. So 1,580 then 1,500."""
    r = Reads()
    write(tmp_path / "raw", "a", r.good(1500) + r.with_n(100) + r.no_primer(50) + r.good(30, length=120))
    done, samples = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode == 0, done.stderr
    a = samples["a"]
    assert (a["raw_reads"]["R1"], a["reads_after_N_filter"]["R1"], a["reads_after_primer_trim"]["R1"]) == (1680, 1580, 1500)
    assert a["pct_retained"]["pair"]["overall"] == pytest.approx(100 * 1500 / 1680, abs=0.01) and not a["flags"]


def test_primers_are_cut_from_both_ends_and_the_insert_is_untouched(tmp_path):
    """A 220 bp amplicon read through its far end: forward primer + insert + reverse complement of the other primer."""
    r = Reads(2)
    inserts, pairs = [], []
    for _ in range(1100):
        ins, f, v = r.bases(220), r.primer(FWD), r.primer(REV)
        inserts.append(ins)
        rc = ins.translate(RC)[::-1]
        pairs.append((f + ins + v.translate(RC)[::-1] + r.bases(10), v + rc + f.translate(RC)[::-1] + r.bases(10)))
    write(tmp_path / "raw", "a", pairs)
    done, _ = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode == 0, done.stderr
    r1, r2 = trimmed(tmp_path / "out", "a_R1_001.fastq.gz"), trimmed(tmp_path / "out", "a_R2_001.fastq.gz")
    same = sum(x == i and y == i.translate(RC)[::-1] for x, y, i in zip(r1, r2, inserts))
    assert len(r1) == len(inserts) and same >= 0.98 * len(inserts)  # a random insert can end like a primer start


@pytest.mark.parametrize("bad", ["all_n", "empty"])
def test_one_blank_does_not_stop_the_other_samples(tmp_path, bad):
    """An extraction blank can have no usable read. It once ended the run for every sample."""
    r = Reads(3)
    write(tmp_path / "raw", "a", r.good(1200))
    write(tmp_path / "raw", "blank", r.with_n(5) if bad == "all_n" else [])
    done, samples = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode == 0, done.stderr
    assert samples["a"]["reads_after_primer_trim"]["R1"] == 1200
    assert samples["blank"]["reads_after_primer_trim"]["R1"] == 0
    assert "no_reads_left" in samples["blank"]["flags"] and "cutadapt_failed" not in samples["blank"]["flags"]
    assert "blank" in (tmp_path / "out" / "report.md").read_text()


def test_output_of_an_earlier_run_is_not_counted(tmp_path):
    """Same output folder, second run: the sample now has only N reads, so its old files must not be read."""
    r = Reads(4)
    write(tmp_path / "raw", "a", r.good(1200))
    write(tmp_path / "raw", "b", r.good(1200))
    assert run(tmp_path / "raw", tmp_path / "out")[0].returncode == 0
    write(tmp_path / "raw", "b", r.with_n(50))
    done, samples = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode == 0, done.stderr
    assert samples["b"]["reads_after_primer_trim"]["R1"] == 0
    assert not (tmp_path / "out" / "cutadapt_trimmed" / "b_R1_001.fastq.gz").exists()


def test_swapped_and_primer_free_samples_are_named(tmp_path):
    """Seven good samples hide one swapped and one already-trimmed sample in the pooled check."""
    r = Reads(5)
    for i in range(7):
        write(tmp_path / "raw", f"s{i}", r.good(1000))
    write(tmp_path / "raw", "swap", [(b, a) for a, b in r.good(1000)])
    write(tmp_path / "raw", "nop", r.no_primer(200))
    done, samples = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode == 0, done.stderr
    assert "r1_r2_swapped" in samples["swap"]["flags"] and "primers_not_detected" in samples["nop"]["flags"]
    assert not {"r1_r2_swapped", "primers_not_detected"} & set(samples["s0"]["flags"])


def test_uncompressed_fastq_works(tmp_path):
    write(tmp_path / "raw", "a", Reads(6).good(1100), suffix=".fastq")
    done, samples = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode == 0 and samples["a"]["reads_after_primer_trim"]["R1"] == 1100


@pytest.mark.parametrize("make,message", [
    (lambda r: r.no_primer(500), "Primers not detected"),
    (lambda r: [(b, a) for a, b in r.good(500)], "reverse"),
    (lambda r: r.good(250) + [(b, a) for a, b in r.good(250)], "--allow-mixed-orientation"),
])
def test_wrong_input_stops_before_any_result(tmp_path, make, message):
    write(tmp_path / "raw", "a", make(Reads(7)))
    done, samples = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode != 0 and message in done.stderr and not samples


def test_missing_mate_is_named(tmp_path):
    write(tmp_path / "raw", "a", Reads(8).good(5))
    write(tmp_path / "raw", "b", Reads(8).good(5))
    (tmp_path / "raw" / "b_R2_001.fastq.gz").unlink()
    done, _ = run(tmp_path / "raw", tmp_path / "out")
    assert done.returncode != 0 and "b" in done.stderr and "no matching R2" in done.stderr


def test_outputs_carry_no_absolute_path(tmp_path):
    """AGENTS.md: reports and result files are shared, so they must not hold the user's folder layout."""
    write(tmp_path / "raw", "a", Reads(9).good(1100))
    run(tmp_path / "raw", tmp_path / "out")
    for name in ("report.md", "qc_summary.json"):
        assert str(tmp_path) not in (tmp_path / "out" / name).read_text()


def test_demo_counts_match_the_fastq_and_a_single_flag_stays_a_list(tmp_path):
    """The N filter must remove exactly the pairs that hold an N, counted here from the FASTQ itself.
    One flag was once written as a string, so code looping over `flags` got letters."""
    fixtures = SCRIPT.parent / "tests" / "fixtures"
    r1, r2 = (gzip.decompress((fixtures / f"demo_R{k}.fastq.gz").read_bytes()).decode().splitlines()[1::4] for k in (1, 2))
    clean = sum("N" not in a and "N" not in b for a, b in zip(r1, r2))
    done = subprocess.run(["Rscript", str(SCRIPT), "--demo", "--output", str(tmp_path)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    demo = json.loads((tmp_path / "qc_summary.json").read_text())["samples"][0]
    assert (demo["raw_reads"]["R1"], demo["reads_after_N_filter"]["R1"]) == (len(r1), clean)
    assert demo["flags"] == ["low_read_count"]
