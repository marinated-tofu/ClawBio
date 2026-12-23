"""Known answers for archaic-introgression, from outside this code.

* tests/fixtures/ibdmix_61f89f3_synthetic_lod1.tsv is the output of the authors' own program,
  built from https://github.com/PrincetonUniversity/IBDmix commit 61f89f3 on 2026-12-23 and run as
  `generate_gt -a synthetic_archaic.vcf -m synthetic_modern.vcf -o gt` then
  `ibdmix -g gt -o out -d 1 --inclusive-end --more-stats -e 0.002`.
* Chen et al. 2020, Cell 180:677-687: error rates, LOD >= 4, 50 kb, ten individuals or more.
* EIGENSOFT CONVERTF/README: .geno digits are copies of the reference allele.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))
import archaic_introgression as ai  # noqa: E402
import pipeline as pl  # noqa: E402

REFERENCE = Path(__file__).parent / "fixtures" / "ibdmix_61f89f3_synthetic_lod1.tsv"
MODERN = SKILL_DIR / "examples" / "synthetic_modern.vcf"
ARCHAIC = SKILL_DIR / "examples" / "synthetic_archaic.vcf"
HEAD = "##fileformat=VCFv4.2\n{extra}#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t"


def vcf(path, samples, rows, extra=""):
    text = HEAD.format(extra=extra) + "\t".join(samples) + "\n"
    text += "".join(f"{c}\t{p}\t.\t{r}\t{a}\t.\tPASS\t.\tGT\t" + "\t".join(g) + "\n" for c, p, r, a, g in rows)
    path.write_text(text)
    return path


def run(tmp_path, modern, archaic, *extra):
    out = tmp_path / "out"
    code = ai.main(["--input", str(modern), "--archaic", str(archaic), "--output", str(out), *extra])
    return code, out


def rewrite(source, target, change):
    """Copy a VCF, passing the fields of each record through `change`."""
    lines = source.read_text().splitlines()
    target.write_text("\n".join(ln if ln.startswith("#") else "\t".join(change(ln.split("\t"))) for ln in lines) + "\n")
    return target


# ---- the published program -------------------------------------------------------------------


def test_same_segments_and_scores_as_the_authors_program():
    """All segments above LOD 1: same people, same ends, same LOD, same count of supporting sites."""
    ours = {(s.sample, s.start, s.end): (s.score, s.num_variants) for s in ai.run_ibdmix(MODERN, ARCHAIC, lod_threshold=1.0)}
    with open(REFERENCE) as fh:
        theirs = {(r["ID"], int(r["start"]), int(r["end"])): (float(r["slod"]), int(r["positive_lods"]))
                  for r in csv.DictReader(fh, delimiter="\t")}
    assert len(theirs) > 100 and ours.keys() == theirs.keys()
    for key, (score, n) in theirs.items():
        assert ours[key][0] == pytest.approx(score, rel=1e-4) and ours[key][1] == n, key


def test_demo_finds_the_three_planted_carriers(tmp_path):
    """The demo was simulated with one archaic haplotype, 17.0 to 17.2 Mb, in P03, P11 and P17 only."""
    assert ai.main(["--demo", "--output", str(tmp_path)]) == 0
    result = json.loads((tmp_path / "introgression_results.json").read_text())
    assert {s["sample"] for s in result["segments"]} == {"P03", "P11", "P17"}
    for s in result["segments"]:
        assert min(s["end"], 17_200_000) - max(s["start"], 17_000_000) > 180_000
    assert result["num_samples"] == len(result["summary"]) == 20


# ---- the score, by hand ----------------------------------------------------------------------


def test_site_scores_by_hand():
    """Chen et al. 2020 with h = 0.01 and s = min(2 * MAF, 0.002). Allele frequency 0.5 gives s = 0.002:
    same = 0.99*0.998 + 0.01*0.002 = 0.98804, different = 0.99*0.002 + 0.01*0.998 = 0.01196,
    norm = 1 - 0.01*0.99 = 0.9901. Archaic 2: modern 2 = log10(0.98804/0.5/0.9901) = 0.30012,
    modern 1 = log10((0.98804 + 0.01196)/0.5/(2*0.9901)) = 0.00432, modern 0 = log10(0.01196/0.5/0.9901) = -1.61693."""
    modern = np.array([[2], [2], [1], [1], [0], [0], [-1]])
    got = ai.site_lods(np.array([2]), modern)[:, 0]
    np.testing.assert_allclose(got, [0.30012, 0.30012, 0.00432, 0.00432, -1.61693, -1.61693, 0], atol=2e-5)


def test_shared_reference_alleles_alone_are_not_archaic_ancestry(tmp_path):
    """Everyone is 0/0 where the archaic is 0/0: likelihoods are equal, so the evidence is nil.
    The old score added 0.1 per such site and called a segment after 40."""
    rows = [("1", 1000 * i, "A", "G", ["0/0"] * 12) for i in range(1, 400)]
    modern = vcf(tmp_path / "m.vcf", [f"S{i}" for i in range(12)], rows)
    archaic = vcf(tmp_path / "a.vcf", ["Vindija33.19"], [(*r[:4], ["0/0"]) for r in rows])
    assert ai.run_ibdmix(modern, archaic, lod_threshold=1) == []


def test_segment_ends_at_the_peak_not_where_the_score_ran_out():
    """Running total 2, 4, 3, 1, -1: the peak is 4 at the second site. Then 5 alone is a second segment."""
    assert ai.call_segments([2, 2, -1, -2, -2, 5], [10, 20, 30, 40, 50, 60], 3) == [(10, 20, 4.0, 2), (60, 60, 5.0, 1)]


@given(st.lists(st.floats(-3, 3), min_size=1, max_size=40), st.floats(0.1, 5))
@settings(deadline=None)
def test_segments_are_disjoint_and_score_what_their_sites_add_up_to(lods, threshold):
    segments = ai.call_segments(lods, list(range(len(lods))), threshold)
    last = -1
    for start, end, score, _ in segments:
        assert last < start <= end and score >= threshold
        assert score == pytest.approx(math.fsum(lods[start:end + 1]), abs=1e-9)
        last = end


@given(st.integers(0, 2), st.lists(st.integers(-1, 2), min_size=3, max_size=20))
@settings(deadline=None)
def test_naming_the_alleles_the_other_way_round_gives_the_same_score(archaic, genotypes):
    """The likelihood does not know which allele is called REF."""
    modern = np.array(genotypes)[:, None]
    flipped = np.where(modern < 0, -1, 2 - modern)
    a, b = ai.site_lods(np.array([archaic]), modern), ai.site_lods(np.array([2 - archaic]), flipped)
    np.testing.assert_allclose(a, b, atol=1e-9)
    assert np.isfinite(a).all() and (a[modern < 0] == 0).all()


# ---- matching sites --------------------------------------------------------------------------


def test_positions_are_matched_within_a_chromosome(tmp_path):
    """The planted block moved to chr5 in the archaic file only is no longer at the same place in the genome."""
    archaic = rewrite(ARCHAIC, tmp_path / "a.vcf", lambda f: ["5", *f[1:]])
    code, out = run(tmp_path, MODERN, archaic)
    assert code == 1 and not out.exists()


def test_each_chromosome_is_reported_under_its_own_name(tmp_path):
    """Same data twice, as chr21 and chr22: three segments on each. The first chromosome once named them all."""
    files = []
    for source in (MODERN, ARCHAIC):
        lines = source.read_text().replace("##contig=<ID=22,length=51304566>\n", "").splitlines()
        body = [ln for ln in lines if ln[0] != "#"]
        path = tmp_path / source.name
        path.write_text("\n".join([ln for ln in lines if ln[0] == "#"]
                                  + ["21" + ln[2:] for ln in body] + body) + "\n")
        files.append(path)
    code, out = run(tmp_path, *files)
    result = json.loads((out / "introgression_results.json").read_text())
    assert code == 0 and sorted(s["chrom"] for s in result["segments"]) == ["21"] * 3 + ["22"] * 3


def test_chr_prefix_and_gzip_do_not_matter(tmp_path):
    plain = rewrite(MODERN, tmp_path / "m.vcf", lambda f: ["chr22", *f[1:]])
    gz = tmp_path / "m.vcf.gz"
    gz.write_bytes(gzip.compress(plain.read_bytes()))
    assert len(ai.run_ibdmix(gz, ARCHAIC, min_length=50_000)) == 3


def test_a_different_alt_allele_is_not_shared(tmp_path):
    """Modern A>G and archaic A>T at one position are different mutations."""
    other = {"A": "C", "C": "G", "G": "T", "T": "A"}

    def swap(f):
        if f[4] != ".":
            f[4] = next(b for b in "ACGT" if b not in (f[3], f[4], other[f[4]]))
        return f
    _, _, _, qc = ai.load_panels(MODERN, rewrite(ARCHAIC, tmp_path / "a.vcf", swap))
    assert qc["alt_mismatch"] > 200
    assert ai.run_ibdmix(MODERN, tmp_path / "a.vcf", min_length=50_000) == []


# ---- input that cannot give an answer --------------------------------------------------------


def test_different_builds_stop_the_run(tmp_path, capsys):
    """chr22 is 51,304,566 bp in GRCh37 and 50,818,468 bp in GRCh38 (NCBI assembly reports)."""
    modern = tmp_path / "m.vcf"
    modern.write_text(MODERN.read_text().replace("51304566", "50818468"))
    code, out = run(tmp_path, modern, ARCHAIC)
    assert code == 1 and "genome build" in capsys.readouterr().err and not out.exists()


def test_disagreeing_reference_bases_stop_the_run(tmp_path, capsys):
    other = {"A": "C", "C": "G", "G": "T", "T": "A"}
    archaic = rewrite(ARCHAIC, tmp_path / "a.vcf", lambda f: [*f[:3], other[f[3]], *f[4:]])
    code, _ = run(tmp_path, MODERN, archaic)
    assert code == 1 and "genome build" in capsys.readouterr().err


def test_fewer_than_ten_people_is_refused(tmp_path, capsys):
    """Chen et al. 2020: "We therefore recommend that IBDmix be used with sampled human populations of
    10 individuals or more". With one person the frequency is that person's own genotype."""
    one = tmp_path / "one.vcf"
    one.write_text("\n".join(ln if ln.startswith("##") else "\t".join(ln.split("\t")[:10])
                             for ln in MODERN.read_text().splitlines()) + "\n")
    code, out = run(tmp_path, one, ARCHAIC)
    assert code == 1 and "at least 10" in capsys.readouterr().err and not out.exists()


def test_mistyped_sample_is_an_error_and_frequencies_use_everyone(tmp_path, capsys):
    code, _ = run(tmp_path, MODERN, ARCHAIC, "--samples", "P99")
    assert code == 1 and "P99" in capsys.readouterr().err
    whole = [s for s in ai.run_ibdmix(MODERN, ARCHAIC) if s.sample == "P11"]
    assert ai.run_ibdmix(MODERN, ARCHAIC, samples=["P11"]) == whole


def test_person_without_a_segment_is_still_in_the_result(tmp_path):
    code, out = run(tmp_path, MODERN, ARCHAIC, "--samples", "P01,P11")
    result = json.loads((out / "introgression_results.json").read_text())
    assert code == 0 and result["num_samples"] == 2
    assert result["summary"]["P01"]["total_segments"] == 0 and result["summary"]["P11"]["total_segments"] == 1


@pytest.mark.parametrize("name,label", [
    ("Denisova", "Denisovan"), ("AltaiDenisova", "Denisovan"), ("Vindija33.19", "Neanderthal"),
    ("AltaiNeandertal", "Neanderthal"), ("X1", "unspecified archaic (X1)"),
])
def test_source_comes_from_the_archaic_file(name, label):
    """Every segment was once called Neanderthal, also when compared with the Denisova genome."""
    assert ai.archaic_label(name) == label


def test_several_archaic_genomes_need_a_choice(tmp_path, capsys):
    text = ARCHAIC.read_text().splitlines()
    both = tmp_path / "a.vcf"
    both.write_text("\n".join(ln if ln.startswith("##") else ln + "\t" + ("Denisova" if ln[0] == "#" else "0/0")
                              for ln in text) + "\n")
    assert run(tmp_path, MODERN, both)[0] == 1
    assert "Denisova" in capsys.readouterr().err
    code, out = run(tmp_path, MODERN, both, "--archaic-sample", "Denisova")
    assert code == 0 and json.loads((out / "introgression_results.json").read_text())["archaic_source"] == "Denisovan"


def test_output_files_match_skill_md(tmp_path):
    assert ai.main(["--demo", "--output", str(tmp_path)]) == 0
    text = (SKILL_DIR / "SKILL.md").read_text()
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert path.name in text, f"SKILL.md does not mention {path.name}"
    report = (tmp_path / "report.md").read_text()
    assert "not a medical device" in report and "**not** a percentage" in report
    assert str(SKILL_DIR) not in report


# ---- EIGENSTRAT ------------------------------------------------------------------------------


def eigenstrat(tmp_path, snps, geno, n):
    (tmp_path / "x.ind").write_text("".join(f"I{i} U P\n" for i in range(n)))
    (tmp_path / "x.snp").write_text("".join(" ".join(map(str, s)) + "\n" for s in snps))
    (tmp_path / "x.geno").write_text("\n".join(geno) + "\n")
    return tmp_path / "x.ind", tmp_path / "x.snp", tmp_path / "x.geno"


def test_geno_digit_two_is_homozygous_reference(tmp_path):
    """EIGENSOFT CONVERTF/README: "2 means two copies of reference allele", "9 means missing data"."""
    _, _, geno = eigenstrat(tmp_path, [], ["2109"], 4)
    np.testing.assert_array_equal(pl.read_eigenstrat_geno(geno, 4, 1)[:, 0], [0, 1, 2, -1])


def test_alleles_are_lined_up_between_eigenstrat_and_vcf(tmp_path):
    """.snp lists reference then variant. Site 100 agrees with the VCF, 200 is swapped, 300 is another variant."""
    files = eigenstrat(tmp_path, [("a", 1, 0, 100, "A", "G"), ("b", 1, 0, 200, "G", "A"), ("c", 1, 0, 300, "A", "T")],
                       ["20", "20", "20"], 2)
    archaic = vcf(tmp_path / "a.vcf", ["Denisova"], [("chr1", p, "A", "G", ["1/1"]) for p in (100, 200, 300)])
    table, positions, _ = pl.build_genotype_table(*files, archaic, chrom="1")
    assert positions == [100, 200]
    # In copies of the .snp variant allele: archaic GG is 2 at A>G and 0 at G>A.
    np.testing.assert_array_equal(table, [[2, 0], [0, 0], [2, 2]])


def test_missing_chromosome_file_is_not_zero_segments(tmp_path):
    files = eigenstrat(tmp_path, [("a", 1, 0, 100, "A", "G")], ["20"], 2)
    with pytest.raises(RuntimeError, match="chr1"):
        pl.run_full_genome(*files, str(tmp_path / "none{chrom}.vcf"), tmp_path / "o", n_workers=1)
    assert not (tmp_path / "o" / "segment_summary.csv").exists()


def test_genotype_rows_must_match_the_snp_file(tmp_path):
    _, _, geno = eigenstrat(tmp_path, [], ["20"], 2)
    with pytest.raises(ValueError, match="rows"):
        pl.read_eigenstrat_geno(geno, 2, 3)
