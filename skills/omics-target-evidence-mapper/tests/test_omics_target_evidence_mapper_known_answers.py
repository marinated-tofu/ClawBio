"""Known-answer and property tests for omics-target-evidence-mapper.

Expected values come from outside the implementation:

* The ClawBio output and safety contract in AGENTS.md — every skill script takes
  ``--input``, ``--output`` and ``--demo``; every report carries the ClawBio
  medical disclaimer verbatim; every run writes ``report.md`` plus a
  ``result.json`` envelope and a ``reproducibility/`` bundle; a report must not
  contain an input's absolute path.
* The skill's own published contract in
  ``skills/omics-target-evidence-mapper/SKILL.md``.
* Fixed response payloads in the shapes the four public APIs document, so the
  parsers are checked against a recorded response rather than against
  themselves: UniProtKB search returns ``results[].primaryAccession`` /
  ``uniProtkbId`` / ``proteinDescription.recommendedName.fullName.value``; NCBI
  E-utilities ESearch returns ``esearchresult.idlist`` and ESummary returns
  ``result[<pmid>]``; the ClinicalTrials.gov v2 API returns
  ``studies[].protocolSection.identificationModule.nctId``; the Open Targets
  GraphQL API returns ``data.<alias>.hits[].id``.
* Hand arithmetic over the documented ``--max-papers`` / ``--max-trials`` bounds.

The four services are unreachable from the test environment, so nothing here
asserts a live value; the point of these cases is that the skill says when a
source was unreachable instead of reporting an empty search.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

MODULE_PATH = SKILL_DIR / "omics_target_evidence_mapper.py"
SPEC = importlib.util.spec_from_file_location("omics_target_evidence_mapper_ka", MODULE_PATH)
mapper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mapper)

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device and does "
    "not provide clinical diagnoses. Consult a healthcare professional before making "
    "any medical decisions."
)

# A UniProtKB search response, in the shape the REST API documents.
UNIPROT_PAYLOAD = {
    "results": [
        {
            "primaryAccession": "X00000",
            "uniProtkbId": "DEMO1_HUMAN",
            "proteinDescription": {
                "recommendedName": {"fullName": {"value": "Synthetic demo receptor 1"}}
            },
            "organism": {"scientificName": "Homo sapiens"},
        }
    ]
}


def run_cli(argv):
    """Run main() with argv, returning the SystemExit code (0 when it returns)."""
    old = sys.argv
    sys.argv = ["omics_target_evidence_mapper.py", *argv]
    try:
        mapper.main()
        return 0
    except SystemExit as exc:  # argparse / explicit exits
        return exc.code if exc.code is not None else 0
    finally:
        sys.argv = old


# ---------------------------------------------------------------------------
# The demo must not need the network
# ---------------------------------------------------------------------------


class TestOfflineDemo:
    """AGENTS.md: "--demo" is how a user with no input file sees the skill work,
    and demo data is "a small synthetic dataset". The demo used to issue four
    live HTTP requests, so on any machine without access to UniProt, Open
    Targets, PubMed and ClinicalTrials.gov it produced a report whose every
    field was None under the heading "Target Summary"."""

    @pytest.fixture(scope="class")
    def out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("otem") / "out"
        assert run_cli(["--demo", "--output", str(path)]) == 0
        return path

    def test_demo_issues_no_requests(self, tmp_path, monkeypatch):
        def explode(*args, **kwargs):
            raise AssertionError("--demo must not touch the network")

        monkeypatch.setattr(mapper.requests, "request", explode)
        assert run_cli(["--demo", "--output", str(tmp_path / "out")]) == 0

    def test_demo_reports_every_source_as_available(self, out):
        evidence = json.loads((out / "evidence.json").read_text())
        for block in ("target_summary", "disease_association", "literature", "trials"):
            assert evidence[block]["status"] == "ok", block

    def test_demo_target_summary_is_populated(self, out):
        target = json.loads((out / "evidence.json").read_text())["target_summary"]
        assert target["protein_name"]
        assert target["primary_accession"]
        assert target["organism"] == "Homo sapiens"

    def test_demo_is_marked_synthetic_in_every_output(self, out):
        """A cached demo response that reads like a real record is worse than no
        demo: its PMIDs and NCT IDs would be quoted as citations."""
        assert "synthetic" in (out / "report.md").read_text().lower()
        evidence = json.loads((out / "evidence.json").read_text())
        assert evidence["query"]["synthetic"] is True

    def test_demo_identifiers_cannot_be_mistaken_for_real_records(self, out):
        evidence = json.loads((out / "evidence.json").read_text())
        for paper in evidence["literature"]["items"]:
            assert paper["pmid"].startswith("0")
        for trial in evidence["trials"]["items"]:
            assert trial["nct_id"] == "NCT00000000"

    def test_demo_is_deterministic(self, tmp_path):
        first, second = tmp_path / "a", tmp_path / "b"
        assert run_cli(["--demo", "--output", str(first)]) == 0
        assert run_cli(["--demo", "--output", str(second)]) == 0
        drop = ("generated_at_utc", "created_at_utc")
        one = json.loads((first / "evidence.json").read_text())
        two = json.loads((second / "evidence.json").read_text())
        for payload in (one, two):
            for key in drop:
                payload["provenance"].pop(key, None)
        assert one == two


# ---------------------------------------------------------------------------
# A cached response file, the offline route for a real query
# ---------------------------------------------------------------------------


class TestCachedMode:
    """SKILL.md documents --cached for replaying a saved response bundle, which
    is the only way to re-run a real query without the network."""

    def test_cached_file_is_used_instead_of_the_network(self, tmp_path, monkeypatch):
        def explode(*args, **kwargs):
            raise AssertionError("--cached must not touch the network")

        monkeypatch.setattr(mapper.requests, "request", explode)
        cache = tmp_path / "saved.json"
        cache.write_text(
            json.dumps(
                {
                    "query": {"gene": "DEMOGENE2", "disease": "synthetic disease"},
                    "target_summary": {"status": "ok", "gene": "DEMOGENE2",
                                       "protein_name": "Synthetic demo protein 2"},
                    "literature": {"status": "no_result", "items": []},
                    "trials": {"status": "no_result", "items": []},
                    "disease_association": {"status": "no_result"},
                }
            )
        )
        out = tmp_path / "out"
        assert run_cli(["--cached", str(cache), "--output", str(out)]) == 0
        evidence = json.loads((out / "evidence.json").read_text())
        assert evidence["query"]["gene"] == "DEMOGENE2"
        assert evidence["target_summary"]["protein_name"] == "Synthetic demo protein 2"

    def test_a_malformed_cache_is_reported_not_raised(self, tmp_path, capsys):
        cache = tmp_path / "bad.json"
        cache.write_text("{not json")
        assert run_cli(["--cached", str(cache), "--output", str(tmp_path / "out")]) == 2
        assert "JSON" in capsys.readouterr().err

    def test_a_missing_cache_is_reported_not_raised(self, tmp_path, capsys):
        assert run_cli(["--cached", str(tmp_path / "nope.json"),
                        "--output", str(tmp_path / "out")]) == 2
        assert "nope.json" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# --input, the ClawBio CLI contract
# ---------------------------------------------------------------------------


class TestInputFile:
    """AGENTS.md Code Style: "Every skill script accepts --input, --output, and
    --demo." The skill took only --gene, so the query file shipped in
    examples/demo_input.json could not be fed to it."""

    def test_the_shipped_example_query_file_is_accepted(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mapper, "safe_request_json", lambda *a, **k: None)
        out = tmp_path / "out"
        assert run_cli(["--input", str(SKILL_DIR / "examples" / "demo_input.json"),
                        "--output", str(out)]) == 0
        evidence = json.loads((out / "evidence.json").read_text())
        assert evidence["query"]["gene"] == "IL6R"
        assert evidence["query"]["disease"] == "coronary artery disease"

    def test_an_input_without_a_gene_is_refused(self, tmp_path, capsys):
        bad = tmp_path / "q.json"
        bad.write_text(json.dumps({"disease": "synthetic disease"}))
        assert run_cli(["--input", str(bad), "--output", str(tmp_path / "out")]) == 2
        assert "gene" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Unreachable sources
# ---------------------------------------------------------------------------


class TestUnreachableSources:
    """An unreachable service must read as unreachable, never as "nothing
    found". The two call for opposite conclusions about a target."""

    @pytest.fixture
    def offline(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mapper, "safe_request_json", lambda *a, **k: None)
        out = tmp_path / "out"
        assert run_cli(["--gene", "DEMOGENE3", "--disease", "synthetic disease",
                        "--output", str(out)]) == 0
        return out

    def test_report_opens_with_a_banner_naming_the_dead_sources(self, offline):
        """The limitations list sat at the foot of the report, below several
        sections of None, so the first thing a reader saw was an empty result."""
        head = (offline / "report.md").read_text().split("## Query")[0]
        assert "unavailable" in head.lower()
        for source in ("UniProt", "PubMed", "ClinicalTrials.gov"):
            assert source in head, source

    def test_report_states_no_evidence_was_retrieved(self, offline):
        text = (offline / "report.md").read_text()
        assert "No literature hits found." not in text
        assert "No trial hits found." not in text

    def test_every_source_status_is_in_the_metadata(self, offline):
        """metadata.json recorded a status only for literature and trials, so a
        downstream reader could not tell whether the target summary or the
        association lookup had failed."""
        status = json.loads((offline / "metadata.json").read_text())["status"]
        assert set(status) == {"target_summary", "disease_association", "literature", "trials"}
        assert all(value == "unavailable" for value in status.values())

    def test_result_json_marks_the_run_as_degraded(self, offline):
        payload = json.loads((offline / "result.json").read_text())
        assert payload["summary"]["sources_unavailable"] == 4
        assert payload["ok"] is False

    def test_no_evidence_is_invented(self, offline):
        evidence = json.loads((offline / "evidence.json").read_text())
        assert evidence["literature"]["items"] == []
        assert evidence["trials"]["items"] == []
        assert evidence["target_summary"].get("protein_name") is None


# ---------------------------------------------------------------------------
# Parsers, against recorded response shapes
# ---------------------------------------------------------------------------


class TestUniProtParsing:
    def test_fields_are_read_from_the_documented_places(self, monkeypatch):
        monkeypatch.setattr(mapper, "safe_request_json", lambda *a, **k: UNIPROT_PAYLOAD)
        got = mapper.fetch_uniprot_summary("DEMOGENE1")
        assert got == {
            "status": "ok",
            "gene": "DEMOGENE1",
            "primary_accession": "X00000",
            "uniprot_id": "DEMO1_HUMAN",
            "protein_name": "Synthetic demo receptor 1",
            "organism": "Homo sapiens",
        }

    def test_an_entry_without_a_recommended_name_does_not_crash(self, monkeypatch):
        monkeypatch.setattr(
            mapper, "safe_request_json",
            lambda *a, **k: {"results": [{"primaryAccession": "X00001"}]},
        )
        got = mapper.fetch_uniprot_summary("DEMOGENE1")
        assert got["status"] == "ok"
        assert got["protein_name"] is None

    def test_the_query_is_restricted_to_reviewed_human_entries(self, monkeypatch):
        seen = {}

        def capture(method, url, *, params=None, **kwargs):
            seen.update(params or {})
            return UNIPROT_PAYLOAD

        monkeypatch.setattr(mapper, "safe_request_json", capture)
        mapper.fetch_uniprot_summary("DEMOGENE1")
        assert "reviewed:true" in seen["query"]
        assert "organism_id:9606" in seen["query"]

    @pytest.mark.parametrize("symbol", ["IL6R AND x", "a:b", "*", "a OR b", ""])
    def test_a_symbol_that_would_alter_the_query_is_refused(self, symbol):
        """The symbol is interpolated into a UniProt query string, so a value
        carrying a space, a colon or a wildcard changes which entry is returned
        while the report still names the symbol the user asked for."""
        with pytest.raises(ValueError, match="gene symbol"):
            mapper.validate_gene_symbol(symbol)

    @pytest.mark.parametrize("symbol", ["IL6R", "HLA-DRB1", "C4orf3", "NKX2-5", "MT-CO1"])
    def test_real_symbol_shapes_are_accepted(self, symbol):
        assert mapper.validate_gene_symbol(symbol) == symbol


class TestPubmedParsing:
    def test_summaries_are_read_by_pmid(self, monkeypatch):
        calls = []

        def fake(method, url, *, params=None, **kwargs):
            calls.append(url)
            if "esearch" in url:
                return {"esearchresult": {"idlist": ["00000001", "00000002"]}}
            return {
                "result": {
                    "00000001": {"title": "Synthetic paper one", "pubdate": "2026",
                                 "source": "Synth J"},
                    "00000002": {"title": "Synthetic paper two", "pubdate": "2025",
                                 "source": "Synth J"},
                }
            }

        monkeypatch.setattr(mapper, "safe_request_json", fake)
        got = mapper.fetch_pubmed_hits("DEMOGENE1", "synthetic disease", 5)
        assert got["status"] == "ok"
        assert [item["pmid"] for item in got["items"]] == ["00000001", "00000002"]
        assert got["items"][0]["title"] == "Synthetic paper one"

    def test_a_pmid_with_no_summary_is_dropped_not_blanked(self, monkeypatch):
        def fake(method, url, *, params=None, **kwargs):
            if "esearch" in url:
                return {"esearchresult": {"idlist": ["00000001", "00000002"]}}
            return {"result": {"00000001": {"title": "Synthetic paper one"}}}

        monkeypatch.setattr(mapper, "safe_request_json", fake)
        got = mapper.fetch_pubmed_hits("DEMOGENE1", None, 5)
        assert [item["pmid"] for item in got["items"]] == ["00000001"]

    def test_the_request_identifies_the_client_to_ncbi(self, monkeypatch):
        """NCBI's E-utilities usage policy asks every automated client to
        identify itself with a tool name; unidentified clients are throttled
        first. The name is generic and carries nothing about the user."""
        seen = {}

        def capture(method, url, *, params=None, **kwargs):
            if "esearch" in url:
                seen.update(params or {})
                return {"esearchresult": {"idlist": []}}
            return {}

        monkeypatch.setattr(mapper, "safe_request_json", capture)
        mapper.fetch_pubmed_hits("DEMOGENE1", None, 5)
        assert seen.get("tool") == "clawbio"
        assert "email" not in seen


class TestTrialsParsing:
    def test_fields_are_read_from_the_protocol_section(self, monkeypatch):
        monkeypatch.setattr(
            mapper, "safe_request_json",
            lambda *a, **k: {
                "studies": [
                    {
                        "protocolSection": {
                            "identificationModule": {"nctId": "NCT00000000",
                                                     "briefTitle": "Synthetic trial"},
                            "statusModule": {"overallStatus": "COMPLETED"},
                            "designModule": {"phases": ["PHASE2", "PHASE3"]},
                        }
                    }
                ]
            },
        )
        got = mapper.fetch_trials("DEMOGENE1", "synthetic disease", 5)
        assert got["items"] == [
            {"nct_id": "NCT00000000", "title": "Synthetic trial",
             "status": "COMPLETED", "phase": "PHASE2"}
        ]


class TestOpenTargetsResolution:
    """The Open Targets step resolves a gene symbol and a disease term to an
    Ensembl gene ID and an EFO ID and reads back their canonical names. It does
    not retrieve an association score, which is what SKILL.md used to claim."""

    def test_status_is_not_ok_when_the_gene_did_not_resolve(self, monkeypatch):
        """With only the disease resolved the block came back "ok" and the
        report showed a matched disease beside a null target, which reads as a
        successful association lookup."""

        def fake(method, url, *, json_body=None, **kwargs):
            if "Search" in json_body["query"]:
                return {"data": {"geneResult": {"hits": []},
                                 "diseaseResult": {"hits": [{"id": "EFO_0000000"}]}}}
            return {"data": {"target": None, "disease": {"id": "EFO_0000000",
                                                         "name": "synthetic disease"}}}

        monkeypatch.setattr(mapper, "safe_request_json", fake)
        got = mapper.fetch_open_targets_evidence("NOTAGENE", "synthetic disease")
        assert got["status"] == "partial"
        assert got["matched_target"] is None
        assert got["target_resolved"] is False
        assert got["disease_resolved"] is True

    def test_both_resolved_is_ok(self, monkeypatch):
        def fake(method, url, *, json_body=None, **kwargs):
            if "Search" in json_body["query"]:
                return {"data": {"geneResult": {"hits": [{"id": "ENSG00000000000"}]},
                                 "diseaseResult": {"hits": [{"id": "EFO_0000000"}]}}}
            return {"data": {"target": {"id": "ENSG00000000000",
                                        "approvedSymbol": "DEMOGENE1"},
                             "disease": {"id": "EFO_0000000", "name": "synthetic disease"}}}

        monkeypatch.setattr(mapper, "safe_request_json", fake)
        got = mapper.fetch_open_targets_evidence("DEMOGENE1", "synthetic disease")
        assert got["status"] == "ok"
        assert got["matched_target"]["approvedSymbol"] == "DEMOGENE1"

    def test_no_disease_term_is_skipped_not_failed(self, monkeypatch):
        monkeypatch.setattr(mapper, "safe_request_json",
                            lambda *a, **k: pytest.fail("no request expected"))
        got = mapper.fetch_open_targets_evidence("DEMOGENE1", None)
        assert got["status"] == "skipped"


# ---------------------------------------------------------------------------
# Output contract
# ---------------------------------------------------------------------------


class TestOutputContract:
    @pytest.fixture(scope="class")
    def out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("otem-contract") / "out"
        assert run_cli(["--demo", "--output", str(path)]) == 0
        return path

    def test_every_promised_file_exists(self, out):
        for name in (
            "report.md",
            "evidence.json",
            "metadata.json",
            "result.json",
            "ro-crate-metadata.json",
            "reproducibility/commands.sh",
            "reproducibility/environment.yml",
            "reproducibility/checksums.sha256",
        ):
            assert (out / name).is_file(), name

    def test_report_carries_the_clawbio_disclaimer_verbatim(self, out):
        """AGENTS.md Safety Boundary 2 requires this sentence in every report.
        The report carried a limitations list but never the disclaimer."""
        assert DISCLAIMER in " ".join((out / "report.md").read_text().split())

    def test_result_json_records_the_sources_it_read(self, out):
        payload = json.loads((out / "result.json").read_text())
        namespaces = {dataset["namespace"] for dataset in payload["datasets"]}
        assert "https://rest.uniprot.org" in namespaces
        assert "https://eutils.ncbi.nlm.nih.gov" in namespaces

    def test_result_json_version_matches_the_skill_md_frontmatter(self, out):
        import re

        import yaml

        text = (SKILL_DIR / "SKILL.md").read_text()
        front = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", text, re.S)[1])
        payload = json.loads((out / "result.json").read_text())
        assert payload["version"] == str(front["metadata"]["version"])

    def test_report_holds_no_absolute_output_path(self, out):
        assert str(out) not in (out / "report.md").read_text()


class TestArgumentValidation:
    """SKILL.md Input Formats caps --max-papers and --max-trials at 20."""

    @pytest.mark.parametrize("flag", ["--max-papers", "--max-trials"])
    @pytest.mark.parametrize("value", ["0", "21", "-3"])
    def test_out_of_range_is_reported_not_raised(self, tmp_path, capsys, flag, value):
        code = run_cli(["--demo", flag, value, "--output", str(tmp_path / "out")])
        assert code == 2
        assert "between 1 and 20" in capsys.readouterr().err

    def test_no_gene_and_no_demo_is_reported_not_raised(self, tmp_path, capsys):
        assert run_cli(["--output", str(tmp_path / "out")]) == 2
        assert "--gene" in capsys.readouterr().err

    @pytest.mark.parametrize("value", ["1", "20"])
    def test_the_documented_bounds_are_inclusive(self, tmp_path, value):
        assert run_cli(["--demo", "--max-papers", value, "--max-trials", value,
                        "--output", str(tmp_path / f"out{value}")]) == 0


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


gene_symbols = st.text(
    alphabet=st.sampled_from("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-"), min_size=1, max_size=12
).filter(lambda s: s[0].isalpha())


@settings(max_examples=200, deadline=None)
@given(symbol=gene_symbols)
def test_accepted_symbols_cannot_change_the_uniprot_query_shape(symbol):
    """Anything the validator accepts must be inert inside the query string."""
    mapper.validate_gene_symbol(symbol)
    assert not set(symbol) & set(' :()"*?\\')


@settings(max_examples=200, deadline=None)
@given(
    status=st.sampled_from(["unavailable", "no_result", "ok", "skipped", "partial"]),
    items=st.lists(st.just({"pmid": "00000001"}), max_size=3),
)
def test_an_unavailable_source_is_never_rendered_as_an_empty_search(status, items):
    evidence = {
        "query": {"gene": "DEMOGENE1", "disease": None, "demo_mode": False, "synthetic": False},
        "target_summary": {"status": status},
        "disease_association": {"status": status},
        "literature": {"status": status, "items": items},
        "trials": {"status": status, "items": []},
        "limitations": [],
    }
    report = mapper.build_report(evidence)
    if status == "unavailable":
        assert "No literature hits found." not in report
        assert "No trial hits found." not in report
