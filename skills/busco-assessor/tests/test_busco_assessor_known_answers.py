"""Known answers for busco-assessor, checked against BUSCO's own source and user guide.

Sources
- BUSCO 5.5.0 source: `run_BUSCO.py` (option names: `--out_path`, `--download_path`), `busco_tools/hmmer.py`
  (`write_output_header`: genome tables have Gene Start, Gene End and Strand before Score; rows of missing BUSCOs hold only
  the id and "Missing"), `BuscoRunner.py` (file names of the summaries).
- BUSCO user guide, https://busco.ezlab.org/busco_userguide.html: tables are in `run_<dataset>/`, summaries are
  `short_summary.specific.<dataset>.<run>.txt`, C = S + D, E = complete matches with internal stop codons, and "Transcriptomes
  and protein sets that are not filtered for isoforms will lead to a high proportion of duplicates".
The stand-in for the `busco` program below accepts only the option names of the real one.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL))
import busco_assessor as ba  # noqa: E402

FAKE = r'''#!{python}
import argparse, pathlib, sys
p = argparse.ArgumentParser()
p.add_argument("-i", "--in"); p.add_argument("-o", "--out"); p.add_argument("-m", "--mode")
p.add_argument("-l", "--lineage_dataset"); p.add_argument("-c", "--cpu"); p.add_argument("-f", "--force", action="store_true")
p.add_argument("--auto-lineage", action="store_true"); p.add_argument("--auto-lineage-euk", action="store_true")
p.add_argument("--auto-lineage-prok", action="store_true"); p.add_argument("--augustus", action="store_true")
p.add_argument("--download_path"); p.add_argument("--out_path")
a = p.parse_args()
lin = a.lineage_dataset or "enterobacterales_odb12"
s, d, f, m = {counts}
n = s + d + f + m
pc = lambda k: round(100 * k / n, 1)
out = pathlib.Path(a.out_path) / a.out
run = out / ("run_" + lin); run.mkdir(parents=True)
text = f"""# BUSCO version is: 6.0.0
# The lineage dataset is: {{lin}} (Creation date: 2025-01-01, number of genomes: 10, number of BUSCOs: {{n}})
# Summarized benchmarking in BUSCO notation for file {{a.__dict__['in']}}
# BUSCO was run in mode: {{a.mode}}

	***** Results: *****

	C:{{pc(s+d)}}%[S:{{pc(s)}}%,D:{{pc(d)}}%],F:{{pc(f)}}%,M:{{pc(m)}}%,n:{{n}},E:1.5%
	{{s+d}}	Complete BUSCOs (C)	(of which 3 contain internal stop codons)
	{{s}}	Complete and single-copy BUSCOs (S)
	{{d}}	Complete and duplicated BUSCOs (D)
	{{f}}	Fragmented BUSCOs (F)
	{{m}}	Missing BUSCOs (M)
	{{n}}	Total BUSCO groups searched
"""
(run / "short_summary.txt").write_text(text)
(out / f"short_summary.specific.{{lin}}.{{a.out}}.txt").write_text(text)
if not a.lineage_dataset:
    (out / f"short_summary.generic.bacteria_odb12.{{a.out}}.txt").write_text(text.replace(lin, "bacteria_odb12"))
(run / "full_table.tsv").write_text(
    "# BUSCO version is: 6.0.0\n# Busco id\tStatus\tSequence\tGene Start\tGene End\tStrand\tScore\tLength\tOrthoDB url\tDescription\n"
    "4421at2\tComplete\tctg1\t190042\t192200\t+\t812.4\t655\thttps://x\tDNA ligase\n"
    "9601at2\tMissing\n")
'''


@pytest.fixture
def fake(tmp_path, monkeypatch):
    def install(counts=(400, 20, 6, 14)):
        d = tmp_path / "bin"
        d.mkdir(exist_ok=True)
        exe = d / "busco"
        exe.write_text(FAKE.format(python=sys.executable, counts=counts))
        exe.chmod(0o755)
        monkeypatch.setenv("PATH", f"{d}{os.pathsep}/usr/bin:/bin")
    return install


@pytest.fixture
def fasta(tmp_path):
    p = tmp_path / "my assembly.fna"
    p.write_text(">ctg1\n" + "ACGTTGCA" * 40 + "\n")
    return p


def cli(*args):
    return subprocess.run([sys.executable, str(SKILL / "busco_assessor.py"), *map(str, args)], capture_output=True, text=True)


def test_real_layout_scores_counts_and_gene_table(fake, fasta, tmp_path):
    """440 markers: 400 S, 20 D, 6 F, 14 M. C = 420/440 = 95.5%."""
    fake()
    out = tmp_path / "out"
    done = cli("--input", fasta, "--lineage", "enterobacterales_odb12", "--output", out)
    assert done.returncode == 0, done.stderr
    r = json.loads((out / "result.json").read_text())
    assert (r["C"], r["S"], r["D"], r["F"], r["M"], r["n"], r["E"]) == (95.5, 90.9, 4.5, 1.4, 3.2, 440, 1.5)
    assert r["counts"] == {"C": 420, "S": 400, "D": 20, "F": 6, "M": 14}
    assert r["busco_version"] == "6.0.0" and r["is_demo"] is False
    report = (out / "report.md").read_text()
    assert "| 4421at2 | Complete | ctg1 | 812.4 | 655 |" in report, "score was once the gene start"
    assert "9601at2 | Missing" in report
    assert "internal stop" in report
    assert str(tmp_path) not in report + json.dumps(r)


def test_rerun_command_keeps_the_lineage_and_quotes_the_path(fake, fasta, tmp_path):
    fake()
    out = tmp_path / "out"
    cli("--input", fasta, "--lineage", "enterobacterales_odb12", "--cpu", 2, "--output", out)
    sh = (out / "reproducibility" / "commands.sh").read_text()
    assert "--lineage enterobacterales_odb12" in sh and "--cpu 2" in sh and f"'{fasta}'" in sh
    assert subprocess.run(["bash", "-n", str(out / "reproducibility" / "commands.sh")]).returncode == 0


def test_auto_lineage_reports_the_specific_dataset(fake, fasta, tmp_path):
    fake()
    out = tmp_path / "out"
    assert cli("--input", fasta, "--auto-lineage-prok", "--output", out).returncode == 0
    assert json.loads((out / "result.json").read_text())["lineage"] == "enterobacterales_odb12"


def test_finished_busco_folder_can_be_reported_without_busco(fake, fasta, tmp_path, monkeypatch):
    fake()
    subprocess.run(["busco", "-i", str(fasta), "-m", "genome", "-l", "fungi_odb12", "--out_path", str(tmp_path), "-o", "cluster_run"], check=True)
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    out = tmp_path / "out"
    done = cli("--busco-dir", tmp_path / "cluster_run", "--output", out)
    assert done.returncode == 0, done.stderr
    r = json.loads((out / "result.json").read_text())
    assert r["lineage"] == "fungi_odb12" and r["counts"]["M"] == 14


@pytest.mark.parametrize("mode", ["transcriptome", "proteins"])
def test_duplicates_in_transcripts_and_proteins_are_read_as_isoforms(fake, tmp_path, mode):
    fake((200, 200, 20, 20))
    f = tmp_path / ("x.faa" if mode == "proteins" else "x.fa")
    f.write_text(">a\n" + ("MKLVEEWQRSTP" * 9 if mode == "proteins" else "ACGT" * 30) + "\n")
    out = tmp_path / "out"
    assert cli("--input", f, "--mode", mode, "--lineage", "insecta_odb12", "--output", out).returncode == 0
    report = (out / "report.md").read_text()
    assert "isoform" in report and "assembly redundancy" not in report and "reassembl" not in report


def test_zero_percent_points_to_lineage_or_input_not_to_a_bad_assembly(fake, fasta, tmp_path):
    fake((0, 0, 0, 100))
    out = tmp_path / "out"
    cli("--input", fasta, "--lineage", "insecta_odb12", "--output", out)
    assert "wrong lineage" in (out / "report.md").read_text()


@pytest.mark.parametrize("text,mode,why", [
    ("", "genome", "no sequence"),
    ("not a fasta\n", "genome", "FASTA"),
    (">p\n" + "MKLVEEWQRSTPHDF" * 9 + "\n", "genome", "protein"),
    (">p\n" + "MKLVEEWQRSTPHDF" * 9 + "\n", "transcriptome", "protein"),
    (">n\n" + "ACGTTGCANN" * 20 + "\n", "proteins", "nucleotide"),
])
def test_unusable_input_is_refused(fake, tmp_path, text, mode, why):
    fake()
    f = tmp_path / "in.fasta"
    f.write_text(text)
    out = tmp_path / "out"
    done = cli("--input", f, "--mode", mode, "--lineage", "fungi_odb12", "--output", out)
    assert done.returncode == 1 and why in done.stderr and "Traceback" not in done.stderr
    assert not (out / "report.md").exists()


def test_missing_file_and_missing_busco_give_no_score(tmp_path, fasta, monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    done = cli("--input", tmp_path / "nope.fna", "--output", tmp_path / "o1")
    assert done.returncode == 1 and "not found" in done.stderr and "nope.fna" in done.stderr
    done = cli("--input", fasta, "--output", tmp_path / "o2")
    assert done.returncode == 1 and "nothing was measured" in done.stderr.lower()
    assert not (tmp_path / "o2" / "report.md").exists()


def test_demo_says_it_is_invented_and_its_numbers_agree(tmp_path):
    """118 + 3 + 3 = 124 markers: S 115/124 = 92.7%, D, F and M 3/124 = 2.4%."""
    assert cli("--demo", "--output", tmp_path).returncode == 0
    r = json.loads((tmp_path / "result.json").read_text())
    assert (r["C"], r["S"], r["D"], r["F"], r["M"]) == (95.2, 92.7, 2.4, 2.4, 2.4)
    assert r["is_demo"] is True
    assert "invented" in (tmp_path / "report.md").read_text().split("## Completeness")[0]


@pytest.mark.parametrize("hint", ["Plasmodium falciparum, human malaria parasite", "rat hookworm", "rice blast fungus",
                                  "mouse-ear cress plant", "yeast from human gut", "chicken mite", "human virus"])
def test_a_host_name_does_not_choose_the_dataset(hint):
    """Two different groups, or a parasite of a host, must not pick the host's dataset."""
    assert ba.infer_lineage(hint) == ("--auto-lineage", None)


@pytest.mark.parametrize("hint", ["Streptococcus isolated from human sputum", "mouse gut bacteria"])
def test_named_bacteria_win_over_the_host(hint):
    assert ba.infer_lineage(hint)[0] == "--auto-lineage-prok"


@pytest.mark.parametrize("rank,name,dataset", [
    ("kingdom", "Metazoa", "metazoa_odb10"), ("clade", "Embryophyta", "embryophyta_odb10"), ("domain", "Archaea", "archaea_odb12"),
])
def test_taxonomy_ranks_used_by_ncbi(rank, name, dataset):
    """NCBI Taxonomy: Metazoa is a kingdom, Embryophyta a clade, Archaea a domain (a superkingdom before 2025)."""
    assert ba.ncbi_lineage_to_busco([{"rank": rank, "name": name}]) == ("--lineage", dataset)


def test_a_sea_squirt_is_not_a_vertebrate():
    lin = [{"rank": "kingdom", "name": "Metazoa"}, {"rank": "phylum", "name": "Chordata"}, {"rank": "subphylum", "name": "Tunicata"}]
    assert ba.ncbi_lineage_to_busco(lin)[1] == "metazoa_odb10"


@given(st.lists(st.integers(0, 3000), min_size=4, max_size=4).filter(sum))
def test_counts_are_read_not_recomputed(tmp_path_factory, k):
    s, d, f, m = k
    n = sum(k)
    p = tmp_path_factory.mktemp("s") / "short_summary.txt"
    p.write_text(f"C:{round(100*(s+d)/n,1)}%[S:{round(100*s/n,1)}%,D:{round(100*d/n,1)}%],F:{round(100*f/n,1)}%,M:{round(100*m/n,1)}%,n:{n}\n"
                 f"\t{s+d}\tComplete BUSCOs (C)\n\t{s}\tComplete and single-copy BUSCOs (S)\n\t{d}\tComplete and duplicated BUSCOs (D)\n"
                 f"\t{f}\tFragmented BUSCOs (F)\n\t{m}\tMissing BUSCOs (M)\n\t{n}\tTotal BUSCO groups searched\n")
    got = ba.parse_short_summary(p)["counts"]
    assert got == {"C": s + d, "S": s, "D": d, "F": f, "M": m}


def test_skill_md_lists_every_option():
    text = (SKILL / "SKILL.md").read_text()
    for flag in re.findall(r'add_argument\("(--[a-z-]+)"', (SKILL / "busco_assessor.py").read_text()):
        assert flag in text, flag
