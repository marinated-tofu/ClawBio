"""`clawbio run profile --profile <profile.json>` must reach profile-report as its input.

For most skills a --profile is a patient profile to pull the genotype file out of, and run_skill
translates it into that file's path. profile-report is the one skill that reads the profile JSON
itself, so the translation handed it a 23andMe text file and it exited 1 with "is not a
PatientProfile JSON file". `--input profile.json` worked, which hid the bug.
"""

from __future__ import annotations

import pytest

from clawbio.cli import SKILLS, run_skill
from clawbio.common.profile import PatientProfile


@pytest.fixture
def profile_json(tmp_path):
    genotypes = tmp_path / "genotypes.txt"
    genotypes.write_text(
        "# rsid\tchromosome\tposition\tgenotype\n"
        "rs1234567\t1\t100000\tAG\n"
        "rs7654321\t2\t200000\tCC\n"
    )
    profile = PatientProfile.from_genetic_file(str(genotypes), patient_id="PT_TEST_PROFILE")
    path = tmp_path / "PT_TEST_PROFILE.json"
    profile.save(path)
    return path


def test_only_profile_report_consumes_the_profile_json():
    """A marker on one skill, so the translation keeps working for the others."""
    marked = {name for name, info in SKILLS.items() if info.get("consumes_profile_json")}
    assert marked == {"profile"}


def test_run_profile_with_a_profile_path_succeeds(tmp_path, profile_json):
    result = run_skill(
        "profile",
        profile_path=str(profile_json),
        output_dir=str(tmp_path / "out"),
        timeout=300,
    )
    assert result["success"], result.get("stderr", "")[-2000:]
    assert result["exit_code"] == 0
