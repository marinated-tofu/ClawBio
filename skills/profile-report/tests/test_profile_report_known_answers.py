"""Known answers for profile-report. It computes nothing, so the truth is its input: the unified report must not drop,
reverse or overstate what the skills said. `pipeline_profile_2026-12-23.json` is real `clawbio run full-profile` output
(pharmgx, nutrigx, compare; prs could not run) for a 23-SNP synthetic genotype file."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SKILL_DIR), str(SKILL_DIR.parent.parent)]
import profile_report as pr  # noqa: E402

FIXTURE = SKILL_DIR / "tests" / "fixtures" / "pipeline_profile_2026-12-23.json"


@pytest.fixture
def real():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def cli(tmp_path, *args):
    return subprocess.run([sys.executable, str(SKILL_DIR / "profile_report.py"), *map(str, args), "--output",
                           str(tmp_path / "out")], capture_output=True, text=True, timeout=60)


def with_prs(*scores):
    return {"metadata": {"patient_id": "X"}, "genotypes": {},
            "skill_results": {"prs": {"data": {"data": {"results": list(scores)}}}}}


# --- pharmacogenomics -------------------------------------------------------

def test_every_drug_the_reporter_assessed_is_in_the_report(real):
    """17 of 59 drugs, clopidogrel among them, had no usable genotype and vanished from the report."""
    recs = real["skill_results"]["pharmgx"]["data"]["data"]["drug_recommendations"]
    text = pr.generate_profile_report(real)
    names = [d["drug"] for group in recs.values() for d in group]
    assert len(names) == 59 and [n for n in names if n not in text] == []
    assert "No Result: Genotype Data Insufficient (17)" in text


def test_summary_counts_the_drugs_without_a_result(real):
    text = pr.render_executive_summary(real)
    assert "2 drugs to avoid" in text and "17 with no result" in text


def test_counts_come_from_the_lists_when_the_summary_has_none(real):
    """Missing counts were printed as '0 drugs to avoid'."""
    real["skill_results"]["pharmgx"]["data"]["summary"] = {"genes_profiled": 13}
    assert "2 drugs to avoid" in pr.render_executive_summary(real)


def test_absent_counts_are_unknown_not_zero(real):
    real["skill_results"]["pharmgx"]["data"].update(summary={"genes_profiled": 13}, data={"gene_profiles": {"G": {}}})
    text = pr.render_executive_summary(real)
    assert "unknown number of drugs to avoid" in text and "0 drugs" not in text


def test_unknown_classification_is_not_dropped(real):
    real["skill_results"]["pharmgx"]["data"]["data"]["drug_recommendations"]["contraindicated"] = [{"drug": "Testdrug"}]
    assert "Testdrug" in pr.render_pharmgx_section(real)


# --- nutrition ---------------------------------------------------------------

def test_nutrition_says_how_many_domains_were_scored(real):
    """The report said '12 domains assessed' when 3 of 28 SNPs were on the file and most domains were Unknown."""
    scores = real["skill_results"]["nutrigx"]["data"]["data"]["risk_scores"]
    scored = sum(v["score"] is not None for v in scores.values())
    text = pr.render_executive_summary(real)
    assert 0 < scored < len(scores) and f"{scored} of {len(scores)} domains scored" in text
    assert "3 of 28 SNPs" in text and "domains assessed" not in text


def test_no_coverage_is_not_reported_as_no_elevated_domains(real):
    data = real["skill_results"]["nutrigx"]["data"]
    for v in data["data"]["risk_scores"].values():
        v.update(score=None, category="Unknown")
    data["summary"]["moderate_domains"] = []
    text = pr.render_executive_summary(real)
    assert "no elevated domains" not in text and "no domain could be scored" in text


# --- polygenic scores ---------------------------------------------------------

@pytest.mark.parametrize("n,text", [(1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (11, "11th"), (12, "12th"),
                                    (13, "13th"), (21, "21st"), (73, "73rd"), (98, "98th"), (100, "100th")])
def test_ordinals(n, text):
    """The demo printed '73th'."""
    assert pr.ordinal(n) == text


def test_percentile_is_not_rounded_to_the_100th():
    """No one is at or above everyone: 99.7 rounded to '100th'."""
    row = {"trait": "T", "score_id": "PGS1", "percentile": 99.7, "risk_category": "High", "raw_score": 1.0}
    assert "100th" not in pr.generate_profile_report(with_prs(row))


def test_curated_panel_is_illustrative_everywhere():
    """The section says these panels use approximate weights and are not a published score. The PGS Reporting Standards
    (Wand 2021, Nature 591:211) ask for how a score was built and evaluated; these panels have neither."""
    row = {"trait": "Atrial fibrillation", "score_id": "CLAWBIO-AF-12", "curated_demo_panel": True,
           "percentile": 98.0, "risk_category": "Elevated", "raw_score": 1.12}
    text = pr.generate_profile_report(with_prs(row))
    assert "Elevated" not in text and "illustrative percentile (98th)" in text


def test_every_trait_is_in_the_summary():
    """Only the first three were listed, whatever their percentile, and the fourth here is the highest."""
    rows = [{"trait": f"Trait{i}", "score_id": f"PGS{i}", "percentile": p, "risk_category": c, "raw_score": 1.0}
            for i, (p, c) in enumerate([(50, "Average"), (40, "Average"), (30, "Average"), (99, "High")])]
    assert "Trait3" in pr.render_executive_summary(with_prs(*rows))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -3, 140, "98", True])
def test_impossible_percentile_is_not_printed(bad):
    row = {"trait": "T", "score_id": "PGS1", "percentile": bad, "risk_category": "High", "raw_score": float("nan")}
    text = pr.generate_profile_report(with_prs(row))
    assert "nan" not in text and "inf" not in text and "140" not in text and "High T risk" not in text


# --- ancestry and comparison ----------------------------------------------------

def test_overlap_is_read_from_where_genome_compare_writes_it(real):
    """n_overlap is in `summary`. The report printed 'Overlapping SNPs: 0' beside a score based on 14."""
    text = pr.render_ancestry_section(real)
    assert "**Overlapping SNPs**: 14" in text and "**Concordant genotypes**: 9" in text


def test_missing_overlap_is_not_zero(real):
    real["skill_results"]["compare"]["data"]["summary"] = {}
    assert "**Overlapping SNPs**: not recorded" in pr.render_ancestry_section(real)


def test_refused_ancestry_is_reported_as_not_estimated(real):
    """genome-compare refused: 0 of 169 markers. The report left the subject out."""
    assert "Not estimated" in pr.render_ancestry_section(real) and "fewer than the 40" in pr.render_ancestry_section(real)
    assert "ancestry not estimated" in pr.render_executive_summary(real)


def test_relationship_is_carried_over(real):
    assert "no detectable close relationship" in pr.render_ancestry_section(real)


# --- cross-domain ------------------------------------------------------------------

def test_uncalled_gene_is_not_an_insight(real):
    genes = real["skill_results"]["pharmgx"]["data"]["data"]["gene_profiles"]
    assert "**CYP1A2**" in pr.find_cross_domain_insights(real)
    genes["CYP1A2"] = {"diplotype": "NOT_TESTED", "phenotype": "Indeterminate (not genotyped)"}
    assert "**CYP1A2**" not in pr.find_cross_domain_insights(real)


# --- which file, which person, which run ----------------------------------------------

def test_result_from_another_genotype_file_is_flagged(real):
    """One skill's result came from another file, perhaps another person's. They were merged without a word."""
    assert "different genotype file" not in pr.generate_profile_report(real)
    real["skill_results"]["nutrigx"]["data"]["input_checksum"] = "sha256:0000000000000000"
    text = pr.generate_profile_report(real)
    assert "different genotype file" in text.split("## Executive Summary")[0]
    assert pr.input_mismatches(real) == ["nutrigx"]


def test_failed_skill_is_not_counted_as_completed(real):
    real["skill_results"]["pharmgx"]["data"].update(status="error", ok=False)
    text = pr.generate_profile_report(real)
    assert "pharmgx" not in pr.get_completed_skills(real) and "drugs to avoid" not in text
    assert "run failed" in text


def test_demo_is_labelled_synthetic(tmp_path):
    assert cli(tmp_path, "--demo").returncode == 0
    text = (tmp_path / "out" / "profile_report.md").read_text(encoding="utf-8")
    assert "SYNTHETIC DEMO DATA" in text.split("## Executive Summary")[0]
    assert "SYNTHETIC" not in pr.generate_profile_report(json.loads(FIXTURE.read_text(encoding="utf-8")))


def test_demo_file_is_clean_and_uses_dbsnp_positions():
    """GRCh37, dbSNP: rs12248560 chr10:96521657 and rs28399504 chr10:96522463. They were swapped, and the file held an
    author's home path."""
    raw = (SKILL_DIR / "demo_full_profile.json").read_text(encoding="utf-8")
    genotypes = json.loads(raw)["genotypes"]
    assert "/Users/" not in raw
    assert (genotypes["rs12248560"]["pos"], genotypes["rs28399504"]["pos"]) == (96521657, 96522463)


# --- errors -------------------------------------------------------------------------------

@pytest.mark.parametrize("content", ["{not json", "[]", '"text"', "{}", '{"metadata": [], "genotypes": {}}',
                                     '{"metadata": {}, "genotypes": []}',
                                     '{"metadata": {}, "genotypes": {}, "skill_results": []}', ""])
def test_bad_profile_gives_one_line_and_no_report(tmp_path, content):
    path = tmp_path / "p.json"
    path.write_text(content, encoding="utf-8")
    done = cli(tmp_path, "--profile", path)
    assert done.returncode == 1 and done.stderr.startswith("Error:") and "Traceback" not in done.stderr
    assert not (tmp_path / "out").exists()


def test_missing_profile_gives_one_line(tmp_path):
    done = cli(tmp_path, "--profile", tmp_path / "absent.json")
    assert done.returncode == 1 and "Profile not found" in done.stderr and "Traceback" not in done.stderr


def test_profile_without_results_says_nothing_was_assessed(tmp_path):
    path = tmp_path / "p.json"
    path.write_text('{"metadata": {"patient_id": "A"}, "genotypes": {}, "skill_results": null}', encoding="utf-8")
    assert cli(tmp_path, "--profile", path).returncode == 0
    result = json.loads((tmp_path / "out" / "result.json").read_text(encoding="utf-8"))
    assert result["summary"]["skills_completed"] == [] and len(result["data"]["skills_missing"]) == 4


def test_result_json_carries_the_warnings(real, tmp_path):
    real["skill_results"]["nutrigx"]["data"]["input_checksum"] = "sha256:0000000000000000"
    path = tmp_path / "p.json"
    path.write_text(json.dumps(real), encoding="utf-8")
    assert cli(tmp_path, "--profile", path).returncode == 0
    data = json.loads((tmp_path / "out" / "result.json").read_text(encoding="utf-8"))["data"]
    assert data["skills_missing"] == ["prs"] and any("nutrigx" in w for w in data["warnings"])


def test_pipe_in_a_value_does_not_break_the_table(real):
    real["skill_results"]["pharmgx"]["data"]["data"]["gene_profiles"]["CYP2D6"]["diplotype"] = "*1|*4"
    row = next(x for x in pr.render_pharmgx_section(real).splitlines() if x.startswith("| CYP2D6"))
    assert row.replace("\\|", "").count("|") == 4


# --- properties ------------------------------------------------------------------------------

JSON = st.recursive(st.none() | st.booleans() | st.integers(-5, 5) | st.floats() | st.text(max_size=5),
                    lambda c: st.lists(c, max_size=3) | st.dictionaries(st.text(max_size=5), c, max_size=3), max_leaves=6)


@settings(max_examples=150, deadline=None)
@given(st.data())
def test_a_damaged_block_never_crashes(data):
    """Replace any one block with junk. The report must still come out."""
    profile = json.loads(FIXTURE.read_text(encoding="utf-8"))
    node, path = profile["skill_results"], []
    for _ in range(data.draw(st.integers(1, 5))):
        if not isinstance(node, dict) or not node:
            break
        key = data.draw(st.sampled_from(sorted(node)))
        parent, node = node, node[key]
        path.append(key)
    parent[path[-1]] = data.draw(JSON)
    text = pr.generate_profile_report(profile)
    assert "# Your Genomic Profile" in text and "## Disclaimer" in text


@settings(max_examples=60, deadline=None)
@given(st.dictionaries(st.sampled_from(["avoid", "caution", "standard", "indeterminate"]), st.integers(0, 5))
       .filter(lambda c: any(c.values())))
def test_counts_in_the_summary_equal_the_rows(counts):
    recs = {k: [{"drug": f"{k}{i}"} for i in range(n)] for k, n in counts.items()}
    profile = with_prs()
    profile["skill_results"] = {"pharmgx": {"data": {"summary": {"genes_profiled": 1}, "data": {
        "gene_profiles": {"G": {}}, "drug_recommendations": recs}}}}
    before = copy.deepcopy(profile)
    text = pr.generate_profile_report(profile)
    assert f"{counts.get('avoid', 0)} drugs to avoid" in text and f"{counts.get('indeterminate', 0)} with no result" in text
    assert all(f"| {k}{i} |" in text for k, n in counts.items() for i in range(n)) and profile == before


# --- through the runner ---------------------------------------------------------------------------

def test_runner_accepts_a_profile_as_input(tmp_path):
    """`clawbio.py run profile --profile p.json` hands the script the genotype file as --input, which was an unknown
    argument, so no user profile could be reported through the runner."""
    done = subprocess.run([sys.executable, str(SKILL_DIR.parent.parent / "clawbio.py"), "run", "profile", "--input",
                           str(FIXTURE), "--output", str(tmp_path / "out")], capture_output=True, text=True, timeout=90)
    assert done.returncode == 0, done.stderr
    assert "PIPE001" in (tmp_path / "out" / "profile_report.md").read_text(encoding="utf-8")


def test_genotype_file_is_refused_with_the_way_forward(tmp_path):
    path = tmp_path / "g.txt"
    path.write_text("# rsid\tchromosome\tposition\tgenotype\nrs1\t1\t1\tAA\n", encoding="utf-8")
    done = cli(tmp_path, "--input", path)
    assert done.returncode == 1 and "PatientProfile" in done.stderr and "Traceback" not in done.stderr
