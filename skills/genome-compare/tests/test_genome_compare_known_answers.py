"""Answers from outside this code: published cut-offs, 1000 Genomes labels, hand arithmetic.

The ten validation genomes in `reference/validation_1kg_genotypes.csv` are real 1000 Genomes
Phase 3 genotypes at the panel's markers, with the project's own population labels in
`validation_1kg_labels.json`. They are public, unrestricted reference data, not patient data.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from genome_compare import (  # noqa: E402
    AIMS_PANEL_FILE,
    DEMO_PATIENT_FILE,
    MIN_AIMS,
    compute_ibs,
    compute_kinship,
    estimate_ancestry,
    load_aims_panel,
    run_comparison,
)

REFERENCE = SKILL_DIR / "reference"
PANEL, POPULATIONS = load_aims_panel(AIMS_PANEL_FILE)


def validation_genomes():
    """{sample: {rsid: genotype}} for the bundled 1000 Genomes samples."""
    lines = (REFERENCE / "validation_1kg_genotypes.csv").read_text().splitlines()
    header = lines[0].split(",")
    samples = {name: {} for name in header[3:]}
    for line in lines[1:]:
        parts = line.split(",")
        for name, genotype in zip(header[3:], parts[3:]):
            samples[name][parts[0]] = genotype
    return samples


LABELS = json.loads((REFERENCE / "validation_1kg_labels.json").read_text())


# --- ancestry ---------------------------------------------------------------------------------

@pytest.mark.parametrize("sample", sorted(LABELS))
def test_each_validation_genome_is_assigned_its_own_superpopulation(sample):
    """The 1000 Genomes label is the answer; the panel must put that group on top.

    The previous hand-typed panel gave Manuel Corpas 54.9% EUR and 28.8% AFR, because its
    per-marker frequencies and even some chromosomes were invented, and because its estimator
    assigned each marker whole to one population instead of each allele.
    """
    estimate = estimate_ancestry(validation_genomes()[sample], PANEL, POPULATIONS)
    proportions = estimate["continental"]
    top = max(proportions, key=proportions.get)
    expected = LABELS[sample]["superpopulation"]
    if expected == "AMR":
        # MXL and PEL people carry European, Native American and African ancestry, so a correct
        # estimate need not put AMR on top; it must find a real American component.
        assert proportions["AMR"] > 0.1, proportions
    else:
        assert top == expected, f"{sample} ({LABELS[sample]['population']}): {proportions}"
        # SAS and EUR share much of this panel's signal, so 0.4 is the floor here, not 0.9.
        assert proportions[expected] > 0.4, proportions


def test_demo_genome_matches_its_published_ancestry_report():
    """Manuel Corpas's own 23andMe report: 97.7% European (data/manuel_ancestry.json)."""
    from genome_compare import MANUEL_ANCESTRY_FILE, _parse_genotype_file

    published = json.loads(MANUEL_ANCESTRY_FILE.read_text())["ancestry_composition"]["European"]["total"]
    genotypes, _ = _parse_genotype_file(DEMO_PATIENT_FILE)
    estimate = estimate_ancestry(genotypes, PANEL, POPULATIONS)
    assert estimate["continental"]["EUR"] == pytest.approx(published, abs=0.05)


def test_proportions_sum_to_one_and_count_the_markers_used():
    estimate = estimate_ancestry(validation_genomes()["HG00096"], PANEL, POPULATIONS)
    assert sum(estimate["continental"].values()) == pytest.approx(1.0, abs=0.001)
    assert estimate["n_aims_used"] == len(PANEL) - estimate["n_strand_ambiguous"]
    assert estimate["converged"] is True


def test_a_gene_panel_gets_no_ancestry_estimate():
    """Four markers were reported as a five-continent breakdown; they cannot support one."""
    few = dict(list(validation_genomes()["HG00096"].items())[:4])
    estimate = estimate_ancestry(few, PANEL, POPULATIONS)
    assert estimate["continental"] == {}
    assert "fewer than" in estimate["method"] and str(MIN_AIMS) in estimate["method"]


def test_no_markers_at_all_is_refused_not_split_five_ways():
    """An empty or unrelated file used to come back as 20% of each continent."""
    estimate = estimate_ancestry({}, PANEL, POPULATIONS)
    assert estimate["continental"] == {} and estimate["n_aims_used"] == 0


def test_strand_ambiguous_markers_are_never_used():
    """An A/T or C/G call cannot be placed on a strand, so the allele read may be the wrong one."""
    ambiguous = [m for m in PANEL if {m["ref"], m["alt"]} in ({"A", "T"}, {"C", "G"})]
    assert ambiguous, "the panel should still contain the markers, flagged"
    genotypes = {m["rsid"]: m["ref"] * 2 for m in ambiguous}
    assert estimate_ancestry(genotypes, PANEL, POPULATIONS)["n_aims_used"] == 0


def test_panel_frequencies_and_coordinates_are_well_formed():
    """Every marker needs a real GRCh37 position and five frequencies in [0, 1]."""
    for marker in PANEL:
        assert marker["chrom"] in {str(c) for c in range(1, 23)}, marker
        assert marker["pos_grch37"] > 0 and marker["ref"] != marker["alt"]
        for population in ("afr", "eur", "eas", "sas", "amr"):
            assert 0.0 <= marker[population] <= 1.0, marker


# --- kinship ----------------------------------------------------------------------------------

def test_a_file_against_itself_is_a_duplicate():
    """KING kinship is scaled so a duplicate or identical twin is 0.5 (PLINK 2 --make-king docs)."""
    genotypes = {"rs1": "AG", "rs2": "AA", "rs3": "GG", "rs4": "AG"}
    positions = {rsid: {"chrom": "1", "pos": i} for i, rsid in enumerate(genotypes, start=1)}
    result = compute_kinship(genotypes, dict(genotypes), positions, min_sites=1)
    assert result["kinship"] == 0.5
    assert result["relationship"] == "duplicate sample or identical twin"


def test_kinship_is_hand_computable():
    """phi = (N_AaAa - 2 N_AAaa) / (N_Aa_a + N_Aa_b) = (2 - 2 x 1) / (3 + 3) = 0."""
    a = {"rs1": "AG", "rs2": "AG", "rs3": "AG", "rs4": "AA"}
    b = {"rs1": "AG", "rs2": "AG", "rs3": "AA", "rs4": "GG"}
    positions = {rsid: {"chrom": "2", "pos": 10} for rsid in a}
    result = compute_kinship(a, b, positions, min_sites=1)
    assert (result["n_both_het"], result["n_opposite_homozygote"], result["n_sites"]) == (2, 1, 4)
    assert result["kinship"] == 0.0 and result["ibs0_rate"] == 0.25


def test_unrelated_demo_pair_is_reported_as_unrelated():
    """Two unrelated Europeans. The old report placed IBS 0.74 "between unrelated and first
    cousins", which reads as a relationship where there is none."""
    from genome_compare import REFERENCE_FILE, _parse_genotype_file

    user, positions = _parse_genotype_file(DEMO_PATIENT_FILE)
    reference, _ = _parse_genotype_file(REFERENCE_FILE)
    result = compute_kinship(user, reference, positions)
    assert abs(result["kinship"]) < 0.0442
    assert result["relationship"].startswith("no detectable close relationship")


def test_sex_chromosomes_and_no_calls_are_left_out_of_kinship():
    a = {"rsX": "A", "rsM": "G", "rs1": "AG"}
    b = {"rsX": "A", "rsM": "G", "rs1": "AG"}
    positions = {"rsX": {"chrom": "X", "pos": 1}, "rsM": {"chrom": "MT", "pos": 1}, "rs1": {"chrom": "7", "pos": 1}}
    assert compute_kinship(a, b, positions, min_sites=1)["n_sites"] == 1


def test_no_shared_sites_gives_no_kinship():
    result = compute_kinship({"rs1": "AG"}, {"rs2": "AG"}, {"rs1": {"chrom": "1", "pos": 1}})
    assert result["kinship"] is None and "not estimated" in result["relationship"]


@given(
    genotypes=st.lists(
        st.tuples(st.sampled_from(["AA", "AG", "GG"]), st.sampled_from(["AA", "AG", "GG"])),
        min_size=1, max_size=40,
    )
)
@settings(deadline=None)
def test_kinship_never_exceeds_the_duplicate_value(genotypes):
    """A pair can be no more related than identical, so 0.5 is the ceiling."""
    a = {f"rs{i}": pair[0] for i, pair in enumerate(genotypes)}
    b = {f"rs{i}": pair[1] for i, pair in enumerate(genotypes)}
    positions = {rsid: {"chrom": "1", "pos": 1} for rsid in a}
    result = compute_kinship(a, b, positions, min_sites=1)
    assert result["kinship"] is None or result["kinship"] <= 0.5


# --- IBS and outputs --------------------------------------------------------------------------

def test_ibs_of_a_file_against_itself_is_one():
    genotypes = {"rs1": "AG", "rs2": "AA"}
    score, n_overlap, n_concordant, _ = compute_ibs(genotypes, dict(genotypes))
    assert (score, n_overlap, n_concordant) == (1.0, 2, 2)


def test_report_states_that_ibs_is_not_relatedness(tmp_path):
    """0.74 between strangers is normal; the report must not let it stand as a relationship."""
    out = tmp_path / "out"
    run_comparison(input_path=DEMO_PATIENT_FILE, output_dir=out, no_figures=True, is_demo=True)
    report = (out / "report.md").read_text()
    assert "does not say how related" in report.replace("\n", " ")
    assert "first cousins" not in report.split("## Genome-Wide Similarity")[0].split("| Kinship")[0]
    result = json.loads((out / "result.json").read_text())
    summary = result["summary"] if "summary" in result else result
    assert summary["relationship"].startswith("no detectable close relationship")
    assert summary["kinship"] == pytest.approx(0.0, abs=0.01)


def test_cli_summary_mode_reports_kinship(tmp_path):
    done = subprocess.run([sys.executable, str(SKILL_DIR / "genome_compare.py"), "--demo"],
                          capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stderr
    assert "KING-robust kinship" in done.stdout
    assert "IBS does not measure relatedness" in done.stdout


def test_a_gene_panel_gets_no_kinship_coefficient():
    """A few hundred shared sites cannot separate a first cousin from a stranger, so the earlier
    version's confident coefficient over 4 sites was meaningless. MIN_KINSHIP_SITES is the floor."""
    from genome_compare import MIN_KINSHIP_SITES

    n = MIN_KINSHIP_SITES // 2
    a = {f"rs{i}": "AG" for i in range(n)}
    positions = {rsid: {"chrom": "1", "pos": 1} for rsid in a}
    result = compute_kinship(a, dict(a), positions)
    assert result["kinship"] is None
    assert f"{n:,}" in result["relationship"] and f"{MIN_KINSHIP_SITES:,}" in result["relationship"]


def test_a_womans_x_against_a_mans_is_not_counted_as_zero_shared_alleles():
    """A haploid call against a diploid one has no IBS. Scoring it 0, as the first version did,
    made every X site of a woman compared with a man look like a mismatch."""
    from genome_compare import _ibs_at_site

    assert _ibs_at_site("A", "AA") is None
    woman = {"rsX1": "AA", "rsX2": "GG", "rs1": "AG"}
    man = {"rsX1": "A", "rsX2": "G", "rs1": "AG"}
    positions = {"rsX1": {"chrom": "X", "pos": 1}, "rsX2": {"chrom": "X", "pos": 2},
                 "rs1": {"chrom": "1", "pos": 1}}
    score, n_overlap, n_concordant, _ = compute_ibs(woman, man, positions)
    assert (score, n_overlap, n_concordant) == (1.0, 1, 1)


def test_two_files_with_no_shared_snp_do_not_divide_by_zero():
    score, n_overlap, n_concordant, per_chrom = compute_ibs({"rs1": "AG"}, {"rs2": "AG"})
    assert (score, n_overlap, n_concordant, per_chrom) == (0.0, 0, 0, {})


def test_a_supplied_reference_is_not_labelled_george_church(tmp_path):
    """`--reference other.txt` used to print George Church's name and biography anyway."""
    from genome_compare import REFERENCE_FILE, reference_label

    assert reference_label(REFERENCE_FILE).startswith("George Church")
    other = tmp_path / "friend_23andme.txt"
    other.write_text("# rsid\tchromosome\tposition\tgenotype\nrs1\t1\t1\tAG\n")
    assert reference_label(other) == "friend_23andme.txt"


def test_demo_and_input_together_are_refused():
    """The demo used to win silently, so the user got the demo genome's numbers for their file."""
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "genome_compare.py"), "--demo", "--input", str(DEMO_PATIENT_FILE)],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert "--demo and --input" in proc.stderr


def test_api_reports_kinship_and_real_chromosomes():
    """api.run used to pass no positions, so every site fell in chromosome "?" and kinship, which
    needs autosomes, was never reported at all."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("gc_api", SKILL_DIR / "api.py")
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)

    from genome_compare import REFERENCE_FILE, _parse_genotype_file

    genotypes, _ = _parse_genotype_file(DEMO_PATIENT_FILE)
    result = api.run(genotypes)
    assert "?" not in result["per_chrom"]
    assert result["kinship"]["kinship"] == pytest.approx(0.0, abs=0.01)
    assert result["kinship"]["n_sites"] > 100_000
    assert result["ancestry"]["continental"]["EUR"] > 0.9


def test_autosomal_ibs_leaves_out_the_sex_chromosomes_and_mitochondria():
    """The headline IBS counts X, Y and MT, which are not inherited the way an autosome is; the
    report and result.json now carry the autosome-only figure beside it.

    Hand check: chromosome 1 has two sites sharing 3 of 4 alleles (IBS 0.75), chromosome 2 one
    identical site (1.0), and the X and MT sites below would pull the figure to 0.5 if counted.
    """
    from genome_compare import autosomal_ibs

    per_chrom = {
        "1": {"ibs": 0.75, "n_overlap": 2, "n_concordant": 1},
        "2": {"ibs": 1.0, "n_overlap": 1, "n_concordant": 1},
        "X": {"ibs": 0.0, "n_overlap": 4, "n_concordant": 0},
        "MT": {"ibs": 0.0, "n_overlap": 1, "n_concordant": 0},
    }
    auto = autosomal_ibs(per_chrom)
    assert auto == {"ibs": pytest.approx((0.75 * 2 + 1.0) / 3), "n_overlap": 3, "n_concordant": 2}
    assert autosomal_ibs({"X": per_chrom["X"]}) is None


@pytest.mark.parametrize("name,content,expected", [
    ("notes.txt", b"not a genome\n", "Cannot auto-detect"),
    ("fake.txt.gz", b"xx", "not gzip-compressed"),
])
def test_an_unreadable_input_is_a_message_not_a_traceback(tmp_path, name, content, expected):
    """A ValueError from the format detector and a BadGzipFile from gzip both reached the user as a
    Python traceback, which says nothing they can act on."""
    import subprocess

    path = tmp_path / name
    path.write_bytes(content)
    proc = subprocess.run(
        [sys.executable, str(SKILL_DIR / "genome_compare.py"),
         "--input", str(path), "--output", str(tmp_path / "out")],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert "Traceback" not in proc.stderr, proc.stderr
    assert expected in proc.stderr
