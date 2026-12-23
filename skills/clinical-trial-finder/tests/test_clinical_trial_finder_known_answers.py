"""Known-answer and property tests for clinical-trial-finder.

Expected values come from outside this code:

* `reference/ctgov_brca1_breast_cancer_response.json` - a verbatim ClinicalTrials.gov
  API v2 response for `query.cond=BRCA1 breast cancer`, retrieved 2026-12-23 from
  `https://clinicaltrials.gov/api/v2/studies` (see `reference/PROVENANCE.md`). The
  normalisation and FHIR tests below read their expected NCT IDs, statuses and phases
  out of that file's raw nesting, not out of the skill's own output.
* HL7 FHIR R4 published value sets: `research-study-status`
  (`http://hl7.org/fhir/research-study-status`) and `research-study-phase`
  (`http://terminology.hl7.org/CodeSystem/research-study-phase`), as cited in
  SKILL.md "FHIR resource type".
* The skill's own documented contract in SKILL.md for the `--status` filter, the saved
  response mode and the behaviour when ClinicalTrials.gov cannot be reached.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "clinical_trial_finder.py"
SNAPSHOT = SKILL_DIR / "reference" / "ctgov_brca1_breast_cancer_response.json"

sys.path.insert(0, str(SKILL_DIR))
import api  # noqa: E402
import writers  # noqa: E402


def run_cli(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, timeout=180, cwd=str(SKILL_DIR),
        env=env,
    )


@pytest.fixture(scope="module")
def snapshot() -> dict:
    return json.loads(SNAPSHOT.read_text())


# --------------------------------------------------------------------------
# Normalisation against the real saved response
# --------------------------------------------------------------------------

class TestNormalisationAgainstSavedResponse:
    def test_every_study_keeps_its_own_identity(self, snapshot):
        """Each normalised record must carry the NCT ID, status and phases of the
        study it came from - read here from the raw API nesting, not from the code."""
        for study in snapshot["studies"]:
            proto = study["protocolSection"]
            expected_id = proto["identificationModule"]["nctId"]
            expected_status = proto["statusModule"]["overallStatus"]
            expected_phase = " / ".join(proto.get("designModule", {}).get("phases", []))
            got = api._normalise_trial(study)
            assert got["nct_id"] == expected_id
            assert got["status"] == expected_status
            assert got["phase"] == expected_phase
            assert got["title"] == proto["identificationModule"]["briefTitle"]

    def test_known_records_from_the_2026_12_23_snapshot(self, snapshot):
        """Spot values from the saved response: NCT00673335 is a COMPLETED PHASE3 study
        and NCT06111417 is RECRUITING with no phase (it is not an interventional drug
        trial). Both read from reference/ctgov_brca1_breast_cancer_response.json."""
        by_id = {api._normalise_trial(s)["nct_id"]: api._normalise_trial(s)
                 for s in snapshot["studies"]}
        assert by_id["NCT00673335"]["status"] == "COMPLETED"
        assert by_id["NCT00673335"]["phase"] == "PHASE3"
        assert by_id["NCT06111417"]["status"] == "RECRUITING"
        assert by_id["NCT06111417"]["phase"] == ""

    def test_summary_is_truncated_not_dropped(self, snapshot):
        long_ones = [s for s in snapshot["studies"]
                     if len(s["protocolSection"].get("descriptionModule", {})
                            .get("briefSummary", "")) > 300]
        assert long_ones, "snapshot should contain at least one long summary"
        got = api._normalise_trial(long_ones[0])
        assert got["summary"].endswith("...")
        assert len(got["summary"]) == 303


# --------------------------------------------------------------------------
# FHIR R4 value sets
# --------------------------------------------------------------------------

class TestFhirValueSets:
    """HL7 FHIR R4 research-study-status has exactly these codes:
    active, administratively-completed, approved, closed-to-accrual,
    closed-to-accrual-and-intervention, completed, disapproved, in-review,
    temporarily-closed-to-accrual, temporarily-closed-to-accrual-and-intervention,
    withdrawn. research-study-phase has: n-a, early-phase-1, phase-1, phase-1-phase-2,
    phase-2, phase-2-phase-3, phase-3, phase-4.
    """

    R4_STATUS = {
        "active", "administratively-completed", "approved", "closed-to-accrual",
        "closed-to-accrual-and-intervention", "completed", "disapproved", "in-review",
        "temporarily-closed-to-accrual",
        "temporarily-closed-to-accrual-and-intervention", "withdrawn",
    }
    R4_PHASE = {
        "n-a", "early-phase-1", "phase-1", "phase-1-phase-2", "phase-2",
        "phase-2-phase-3", "phase-3", "phase-4",
    }

    def test_every_mapped_status_is_in_the_r4_value_set(self):
        from constants import FHIR_STATUS as FHIR_STATUS_MAP
        unknown = set(FHIR_STATUS_MAP.values()) - self.R4_STATUS
        assert not unknown, f"not R4 research-study-status codes: {sorted(unknown)}"

    def test_every_mapped_phase_is_in_the_r4_value_set(self):
        from constants import FHIR_PHASE as FHIR_PHASE_MAP
        unknown = set(FHIR_PHASE_MAP.values()) - self.R4_PHASE
        assert not unknown, f"not R4 research-study-phase codes: {sorted(unknown)}"

    def test_bundle_from_the_saved_response_validates(self, snapshot, tmp_path):
        trials = [api._normalise_trial(s) for s in snapshot["studies"]]
        path = writers.write_fhir_bundle(trials, tmp_path)
        bundle = json.loads(path.read_text())
        assert bundle["total"] == len(trials)
        assert writers.validate_fhir_bundle(bundle) == []


# --------------------------------------------------------------------------
# Date normalisation
# --------------------------------------------------------------------------

class TestDateNormalisation:
    @pytest.mark.parametrize("raw,expected", [
        ("2024-01-15", "2024-01-15"),
        ("2024-01", "2024-01"),
        ("January 2024", "2024-01"),
        ("", ""),
    ])
    def test_documented_formats(self, raw, expected):
        """SKILL.md / api._to_fhir_date: CT.gov returns these three shapes."""
        assert api._to_fhir_date(raw) == expected

    @settings(max_examples=50, deadline=None)
    @given(year=st.integers(1990, 2099), month=st.integers(1, 12))
    def test_month_names_round_trip_to_iso(self, year, month):
        from constants import MONTH_NAMES
        name = next(k for k, v in MONTH_NAMES.items() if v == f"{month:02d}")
        assert api._to_fhir_date(f"{name} {year}") == f"{year}-{month:02d}"

    @settings(max_examples=50, deadline=None)
    @given(text=st.text(max_size=20))
    def test_unparseable_dates_are_never_invented(self, text):
        """An unrecognised date must come back unchanged, never guessed into ISO."""
        out = api._to_fhir_date(text)
        assert out == text or api._RE_DATE_MONTH.match(text)


# --------------------------------------------------------------------------
# Saved-response mode (offline) and provenance
# --------------------------------------------------------------------------

class TestSavedResponseMode:
    def test_from_json_reproduces_the_snapshot_without_network(self, tmp_path):
        """`--from-json` reads a saved API response instead of querying, so a run is
        reproducible and works with no network. Every NCT ID in the output must come
        from the file."""
        out = tmp_path / "out"
        proc = run_cli(["--from-json", str(SNAPSHOT), "--query", "BRCA1 breast cancer",
                        "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        summary = json.loads((out / "summary.json").read_text())
        expected = {s["protocolSection"]["identificationModule"]["nctId"]
                    for s in json.loads(SNAPSHOT.read_text())["studies"]}
        assert {t["nct_id"] for t in summary["trials"]} == expected
        assert summary["source"].startswith("saved response")
        assert "ctgov_brca1_breast_cancer_response.json" in summary["source"]
        assert "saved response" in (out / "report.md").read_text().lower()

    def test_missing_saved_file_fails_loudly(self, tmp_path):
        proc = run_cli(["--from-json", str(tmp_path / "nope.json"),
                        "--query", "x", "--output", str(tmp_path / "o")])
        assert proc.returncode != 0
        assert "not found" in (proc.stderr + proc.stdout).lower()
        assert not (tmp_path / "o" / "summary.json").exists()

    def test_truncated_saved_file_is_reported_not_treated_as_zero_trials(self, tmp_path):
        """A file that is not a CT.gov response must not read as "no trials found"."""
        bad = tmp_path / "bad.json"
        bad.write_text('{"studies": [{"protocolSection": ')
        out = tmp_path / "o"
        proc = run_cli(["--from-json", str(bad), "--query", "x", "--output", str(out)])
        assert proc.returncode != 0
        combined = (proc.stderr + proc.stdout).lower()
        assert "json" in combined or "malformed" in combined
        assert not (out / "summary.json").exists()


class TestUnreachableSource:
    def test_network_failure_is_a_clean_error_and_writes_nothing(self, tmp_path, monkeypatch, capsys):
        """SKILL.md Safety: an unreachable registry must be reported as such. A run that
        cannot reach ClinicalTrials.gov must not write a report at all - a report saying
        "0 trials" would read as "no trials exist for this query".

        The failure is injected at the HTTP layer, the way `api._request_with_retry`
        raises after its three retries.
        """
        import clinical_trial_finder as ctf

        def boom(*_a, **_kw):
            raise RuntimeError(
                "ClinicalTrials.gov unreachable after 3 retries: "
                "<urlopen error [Errno -3] Temporary failure in name resolution>"
            )

        monkeypatch.setattr(ctf, "fetch_trials", boom)
        out = tmp_path / "o"
        monkeypatch.setattr(sys, "argv",
                            ["clinical_trial_finder.py", "--query", "BRCA1 breast cancer",
                             "--output", str(out)])
        with pytest.raises(SystemExit) as exc:
            ctf.main()
        message = str(exc.value)
        assert "unreachable" in message.lower()
        assert "no results written" in message.lower()
        assert not (out / "summary.json").exists()
        assert not (out / "report.md").exists()

    def test_retry_gives_up_with_a_named_cause(self, monkeypatch):
        """`_request_with_retry` retries 3 times, then raises naming the last error -
        it never returns an empty body that would normalise to zero trials."""
        calls = []

        def fail(*_a, **_kw):
            calls.append(1)
            raise OSError("connection refused")

        monkeypatch.setattr(api.urllib.request, "urlopen", fail)
        monkeypatch.setattr(api.time, "sleep", lambda *_: None)
        with pytest.raises(RuntimeError, match="unreachable after 3 retries"):
            api._request_with_retry("https://clinicaltrials.gov/api/v2/studies?x=1")
        assert len(calls) == 3


# --------------------------------------------------------------------------
# Status filter provenance
# --------------------------------------------------------------------------

class TestStatusFilterProvenance:
    def test_filtered_summary_records_that_it_is_filtered(self, tmp_path):
        """A `--status RECRUITING` summary.json is a view of the query, not its result.
        profile-report reads summary.json, so the filter and the unfiltered total must
        be recorded or the filtered count reads as the number of trials for the query.
        """
        out = tmp_path / "out"
        proc = run_cli(["--from-json", str(SNAPSHOT), "--query", "BRCA1 breast cancer",
                        "--status", "RECRUITING", "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        summary = json.loads((out / "summary.json").read_text())
        raw = json.loads(SNAPSHOT.read_text())["studies"]
        recruiting = [s for s in raw
                      if s["protocolSection"]["statusModule"]["overallStatus"] == "RECRUITING"]
        assert summary["total"] == len(recruiting)
        assert summary["status_filter"] == "RECRUITING"
        assert summary["total_before_filter"] == len(raw)
        assert "RECRUITING" in (out / "report.md").read_text()

    def test_unfiltered_summary_says_so(self, tmp_path):
        out = tmp_path / "out"
        proc = run_cli(["--from-json", str(SNAPSHOT), "--query", "BRCA1 breast cancer",
                        "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        summary = json.loads((out / "summary.json").read_text())
        assert summary["status_filter"] is None
        assert summary["total_before_filter"] == summary["total"]


class TestReproducibilityBundle:
    """AGENTS.md "Reproducibility": commands.sh is written with
    write_portable_commands_sh so `bash reproducibility/commands.sh` replays from any
    directory, and it must record the run that actually happened.
    """

    def test_commands_sh_records_the_saved_response(self, tmp_path):
        """A `--from-json` run replayed without `--from-json` would go to the live API
        and return different trials - the bundle would not reproduce the report."""
        out = tmp_path / "out"
        proc = run_cli(["--from-json", str(SNAPSHOT), "--query", "BRCA1 breast cancer",
                        "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        script = (out / "reproducibility" / "commands.sh").read_text()
        assert "--from-json" in script
        assert SNAPSHOT.name in script

    def test_commands_sh_is_portable(self, tmp_path):
        """No absolute checkout path, and the output directory is referenced through
        $OUTPUT_DIR so a copied bundle still replays."""
        out = tmp_path / "out"
        proc = run_cli(["--from-json", str(SNAPSHOT), "--query", "BRCA1 breast cancer",
                        "--output", str(out)])
        assert proc.returncode == 0, proc.stderr
        script = (out / "reproducibility" / "commands.sh").read_text()
        assert "CLAWBIO_ROOT" in script
        assert "$OUTPUT_DIR" in script
        assert str(SKILL_DIR) not in script
