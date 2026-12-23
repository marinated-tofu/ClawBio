"""Known answers for the fastreeR wrapper.

- Distances: with every genotype called, 1 - cosine of the one-hot alleles equals the share of alleles that differ, position by
  position. Counted by hand in each docstring, then compared with the real program when it is installed.
- Tree: the fastreeR README names complete linkage as the default. SciPy's complete linkage gives the expected merge heights.
- Failure: fastreeR 2.4.0 ends with exit code 0 and an empty file after an error (seen with a FASTA file given to VCF2TREE).
"""
from __future__ import annotations

import gzip
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "fastreer.py"
sys.path.insert(0, str(SKILL))
import fastreer as fr  # noqa: E402

real = pytest.mark.skipif(not (fr.find_fastreer_bin() and fr.check_java()), reason="fastreeR or Java 11 not installed")


def run(*args, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, env=env)


def vcf(path, rows, samples=("A", "B", "C", "D"), filters=None):
    text = "##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(samples) + "\n"
    for i, row in enumerate(rows):
        flt = filters[i] if filters else "PASS"
        text += f"1\t{100 + i}\t.\tA\tG\t.\t{flt}\t.\tGT\t" + "\t".join(row.split()) + "\n"
    path.write_text(text)
    return path


ROWS = ["0/0 0/0 1/1 0/1", "0/0 0/1 1/1 1/1", "0/1 0/1 0/0 1/1", "1/1 1/1 0/1 0/0"]


def matrix(text):
    rows = [line.split("\t") for line in text.splitlines()[1:]]
    names = [r[0] for r in rows]
    return {(a, names[j]): float(v) for a, *vals in rows for j, v in enumerate(vals)}


@real
def test_distance_is_the_share_of_differing_alleles(tmp_path):
    """A and B differ in 1 of 8 alleles; A and C in 2+2+1+1 = 6; A and D in 1+2+1+2 = 6."""
    done = run("--command", "VCF2DIST", "--input", vcf(tmp_path / "x.vcf", ROWS), "--output", tmp_path / "o")
    assert done.returncode == 0, done.stderr
    d = matrix((tmp_path / "o" / "distances.dist").read_text())
    assert (d["A", "B"], d["A", "C"], d["A", "D"]) == (pytest.approx(1 / 8), pytest.approx(6 / 8), pytest.approx(6 / 8))
    report = (tmp_path / "o" / "report.md").read_text()
    assert "A and B (0.125)" in report


@real
def test_tree_is_complete_linkage(tmp_path):
    from scipy.cluster.hierarchy import linkage
    demo = SKILL / "examples" / "demo_samples.vcf"
    assert run("--command", "VCF2DIST", "--input", demo, "--output", tmp_path / "d").returncode == 0
    assert run("--command", "VCF2TREE", "--input", demo, "--output", tmp_path / "t").returncode == 0
    d = matrix((tmp_path / "d" / "distances.dist").read_text())
    names = sorted({a for a, _ in d})
    heights = linkage([d[a, b] for i, a in enumerate(names) for b in names[i + 1:]], "complete")[:, 2]
    newick = (tmp_path / "t" / "tree.nwk").read_text()

    def height(text):
        found = []

        def node(i):
            if text[i] != "(":
                m = re.match(r"[^:,()]+", text[i:])
                return 0.0, i + m.end()
            i += 1
            while True:
                h, i = node(i)
                m = re.match(r"\d*:([\d.]+)", text[i:])
                h, i = h + float(m.group(1)), i + m.end()
                if text[i] == ")":
                    found.append(round(h, 6))
                    return h, i + 1
                i += 1
        node(0)
        return sorted(found)
    assert height(newick) == pytest.approx(sorted(heights))
    assert "complete linkage" in (tmp_path / "t" / "report.md").read_text().lower()


@real
def test_saved_demo_results_are_what_fastreer_computes(tmp_path):
    """The old demo text paired SAMPLE1 with SAMPLE2. fastreeR pairs SAMPLE2 with SAMPLE5 (0.325)."""
    for command, name, saved in (("VCF2TREE", "tree.nwk", fr.DEMO_NEWICK), ("VCF2DIST", "distances.dist", fr.DEMO_DIST_VCF),
                                 ("FASTA2DIST", "distances.dist", fr.DEMO_DIST_FASTA)):
        assert run("--demo", "--command", command, "--output", tmp_path / command).returncode == 0
        assert (tmp_path / command / name).read_text().strip() == saved.strip()


def test_demo_distances_counted_from_the_demo_vcf():
    genotypes = [line.split("\t")[9:] for line in fr.DEMO_VCF.splitlines() if not line.startswith("#")]
    d = matrix(fr.DEMO_DIST_VCF)
    for i in range(5):
        for j in range(5):
            differing = sum(a != b for row in genotypes for a, b in zip(row[i].split("/"), row[j].split("/")))
            assert d[f"SAMPLE{i + 1}", f"SAMPLE{j + 1}"] == pytest.approx(differing / 40)


def fake(tmp_path, body):
    exe = tmp_path / "bin" / "fastreeR"
    exe.parent.mkdir()
    exe.write_text("#!/bin/bash\n" + body)
    exe.chmod(0o755)
    return {**os.environ, "PATH": f"{exe.parent}{os.pathsep}{os.environ['PATH']}"}


needs_path_lookup = pytest.mark.skipif(
    any((Path(sys.executable).parent / n).exists() for n in ("fastreeR", "fastreer")) or not fr.check_java(),
    reason="the installed fastreeR would be used instead of the stand-in, or Java is missing")


@needs_path_lookup
def test_empty_output_is_a_failure_even_with_exit_code_0(tmp_path):
    env = fake(tmp_path, 'while [ $# -gt 0 ]; do [ "$1" = -o ] && : > "$2"; shift; done; echo "[ERROR] boom" >&2; exit 0\n')
    done = run("--input", vcf(tmp_path / "x.vcf", ROWS), "--output", tmp_path / "o", env=env)
    assert done.returncode != 0 and "boom" in done.stderr
    assert not (tmp_path / "o" / "report.md").exists()


@pytest.mark.parametrize("content,command,why", [
    (">a\nACGT\n>b\nACGA\n", "VCF2TREE", "#CHROM"),
    ("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n1\t1\t.\tA\tG\t.\t.\t.\n", "VCF2TREE", "sample"),
    ("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tA\tB\n", "VCF2DIST", "no variants"),
    ("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tA\tB\n1\t1\t.\tA\tG\t.\t.\t.\tDP\t3\t4\n", "VCF2DIST", "GT"),
    (">a\nACGT\n", "FASTA2DIST", "at least 2"),
    ("((A:1,B:1):1,C:2);\n", "DIST2TREE", "distance matrix"),
])
def test_unusable_input_is_refused(tmp_path, content, command, why):
    f = tmp_path / "in.txt"
    f.write_text(content)
    done = run("--command", command, "--input", f, "--output", tmp_path / "o")
    assert done.returncode != 0 and why in done.stderr and "Traceback" not in done.stderr
    assert not (tmp_path / "o" / "report.md").exists()


@pytest.mark.parametrize("flags", [("--bootstrap", 10, "--window-variants", 2), ("--window-bp", 5, "--window-variants", 2),
                                   ("--command", "VCF2DIST", "--bootstrap", 10)])
def test_options_that_do_not_go_together_are_refused(tmp_path, flags):
    done = run("--input", vcf(tmp_path / "x.vcf", ROWS), "--output", tmp_path / "o", *flags)
    assert done.returncode != 0 and "Traceback" not in done.stderr and "together" in done.stderr


@real
def test_missing_genotypes_are_reported_because_they_look_like_distance(tmp_path):
    """B equals A wherever it is called, but half of B is missing: 1 - 4/sqrt(8*4) = 1 - sqrt(1/2) = 0.293."""
    rows = ["0/0 0/0 1/1 0/1", "0/0 0/0 1/1 1/1", "0/1 ./. 0/0 1/1", "1/1 ./. 0/1 0/0"]
    done = run("--command", "VCF2DIST", "--input", vcf(tmp_path / "x.vcf", rows), "--output", tmp_path / "o")
    d = matrix((tmp_path / "o" / "distances.dist").read_text())
    assert d["A", "B"] == pytest.approx(1 - math.sqrt(0.5))
    report = (tmp_path / "o" / "report.md").read_text()
    assert "B (50%)" in report and "0.29" in report
    assert json.loads((tmp_path / "o" / "result.json").read_text())["missing_rate"]["B"] == 0.5


def test_checks_on_phase_and_filters(tmp_path):
    f = vcf(tmp_path / "x.vcf", ["0|1 1|0 0|0 0|0", "0|0 0|1 0|0 1|1"], filters=["PASS", "LowQual"])
    notes = " ".join(fr.inspect_vcf(f)["notes"])
    assert "phased" in notes and "1 of 2" in notes and "LowQual" in notes


@real
def test_phase_changes_the_distance(tmp_path):
    """0|1 against 1|0 is the same genotype, but both allele positions differ: distance 1."""
    run("--command", "VCF2DIST", "--input", vcf(tmp_path / "x.vcf", ["0|1 1|0 0|0 1|1"]), "--output", tmp_path / "o")
    assert matrix((tmp_path / "o" / "distances.dist").read_text())["A", "B"] == 1


@real
def test_gzipped_fasta_keeps_its_names_and_strand_does_not_matter(tmp_path):
    seq = "ATTGCCAGTTACGGATCCATTGAACCTTGA" * 6
    rc = seq[::-1].translate(str.maketrans("ACGT", "TGCA"))
    f = tmp_path / "s.fa.gz"
    f.write_bytes(gzip.compress(f">fwd one\n{seq}\n>rev\n{rc}\n>other\n{'ACACACGTGTAAAATTTT' * 10}\n".encode()))
    assert run("--command", "FASTA2DIST", "--input", f, "--output", tmp_path / "o").returncode == 0
    data = json.loads((tmp_path / "o" / "result.json").read_text())
    assert data["samples"] == ["fwd", "rev", "other"]
    assert str(tmp_path) not in json.dumps(data)
    d = matrix((tmp_path / "o" / "distances.dist").read_text())
    values = list(d.values())
    assert values[1] == pytest.approx(0, abs=1e-6) and values[2] > 0.05


@real
def test_version_is_the_installed_one(tmp_path):
    run("--demo", "--output", tmp_path)
    shown = json.loads((tmp_path / "result.json").read_text())["fastreer_version"]
    assert shown == fr.fastreer_version(fr.find_fastreer_bin()) and re.match(r"\d+\.\d+", shown)
