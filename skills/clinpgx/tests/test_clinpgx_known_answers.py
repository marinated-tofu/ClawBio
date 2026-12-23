"""Known-answer tests: expected values come from saved ClinPGx API responses.

fixtures/clinpgx_api_2026-10-21.json holds real responses (URLs and dates inside), cut down
to the fields the skill reads. The hand-written mocks in test_clinpgx.py use field names the
API does not have (`relatedGenes` on annotations, `phenotypeCategory`, `testingLevel`), which
is why those tests passed while live reports had blank Gene, Category and Testing columns.
"""

import csv
import json
import re
import sys
from pathlib import Path

import pytest
import requests
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL))

import clinpgx
from clinpgx import ClinPGxClient, query_drug, query_gene

SAVED = json.loads((Path(__file__).parent / "fixtures" / "clinpgx_api_2026-10-21.json").read_text())["responses"]


class FakeResponse:
    def __init__(self, status, body):
        self.status_code, self.body = status, body

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(clinpgx, "RATE_LIMIT_INTERVAL", 0)
    client = ClinPGxClient(tmp_path / "cache")
    client.status = {}
    client.calls = []

    def get(url, params=None, timeout=None):
        endpoint = url.removeprefix(clinpgx.BASE_URL + "/")
        client.calls.append((endpoint, params))
        status = client.status.get(endpoint, 200)
        if isinstance(status, Exception):
            raise status
        return FakeResponse(status, {"status": "success", "data": SAVED[endpoint]["data"]})

    monkeypatch.setattr(client.session, "get", get)
    monkeypatch.setattr(clinpgx, "ClinPGxClient", lambda *a, **k: client)
    return client


def run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["clinpgx.py", *argv])
    try:
        clinpgx.main()
    except SystemExit as stop:
        return stop.code or 0
    return 0


def test_annotation_gene_category_and_variant_are_read_from_a_real_record(client):
    """PA166134797: CYP2C19 / clopidogrel, level 1A, Metabolism/PK (ClinPGx clinical annotation)."""
    rows = query_drug(client, "clopidogrel")["clinical_annotations"]
    row = next(r for r in rows if r["id"] == "PA166134797")
    assert (row["gene"], row["evidence_level"], row["phenotype_category"]) == ("CYP2C19", "1A", "Metabolism/PK")
    assert row["variant"].startswith("CYP2C19*1, *2")
    assert next(r for r in rows if r["id"] == "PA166134662")["variant"] == "rs71647871"
    assert all(r["gene"] and r["phenotype_category"] for r in rows)


def test_strongest_evidence_comes_first(client):
    """ClinPGx levels run 1A > 1B > 2A > 2B > 3 > 4 (clinpgx.org/page/clinAnnLevels); the API returns
    records in no order, so the only 1A record sat 7th behind level 3 and 4 rows."""
    levels = [r["evidence_level"] for r in query_drug(client, "clopidogrel")["clinical_annotations"]]
    assert levels[:2] == ["1A", "2B"] and levels[-1] == "4" and levels == sorted(levels)


def test_label_testing_level_is_read_from_a_real_record(client):
    """PA166104777 (FDA) is Actionable PGx; PA166104841 (EMA) is Informative PGx."""
    levels = {r["id"]: r["testing_level"] for r in query_drug(client, "clopidogrel")["drug_labels"]}
    assert levels["PA166104777"] == "Actionable PGx" and levels["PA166104841"] == "Informative PGx"


def test_drug_query_returns_its_guidelines(client):
    """SKILL.md example: 'Show me CPIC guidelines for warfarin'. ClinPGx lists CPIC PA166104948, DPWG,
    RNPGx and AHA guidelines for clopidogrel; the drug query never asked for guidelines."""
    guidelines = query_drug(client, "clopidogrel")["guidelines"]
    assert {g["source"] for g in guidelines} == {"CPIC", "DPWG", "RNPGx", "AHA"}
    assert ("data/guidelineAnnotation", {"relatedChemicals.name": "clopidogrel"}) in client.calls


def test_guideline_without_dose_table_still_shows_its_recommendation(client, tmp_path, monkeypatch):
    """The CPIC clopidogrel record has dosingInformation false and recommendation true (choose another
    antiplatelet). 'Dosing Info: No' alone reads as 'CPIC has no advice'."""
    assert run_cli(monkeypatch, "--drug", "clopidogrel", "--output", str(tmp_path / "o")) == 0
    report = (tmp_path / "o" / "report.md").read_text()
    line = next(l for l in report.splitlines() if "of CPIC Clinical Guideline" in l)
    assert "| Recommendation |" in report.replace("| Guideline | Source ", "")
    assert [c.strip() for c in line.strip("|").split("|")][1:] == ["CPIC", "Yes", "No"]


def test_http_404_means_no_records_not_a_lost_gene(client):
    """The API answers 404 when a filter matches nothing. A gene with no labels came back 'not found',
    dropping its annotations and guidelines."""
    client.status["data/label"] = 404
    result = query_gene(client, "CYP2D6")
    assert result["found"] and result["drug_labels"] == [] and not result["errors"]
    assert len(result["guidelines"]) == 4


def test_unknown_gene_is_reported_as_not_found(client, tmp_path, monkeypatch):
    client.status["data/gene"] = 404
    assert run_cli(monkeypatch, "--gene", "FAKEGENE", "--output", str(tmp_path / "o")) == 0
    assert "FAKEGENE (not found)" in (tmp_path / "o" / "report.md").read_text()


def test_one_failed_section_is_named_and_the_rest_is_kept(client, tmp_path, monkeypatch, capsys):
    client.status["data/label"] = 500
    assert run_cli(monkeypatch, "--drug", "clopidogrel", "--output", str(tmp_path / "o")) == 0
    report = (tmp_path / "o" / "report.md").read_text()
    assert "PA166134797" in report and re.search(r"drug labels.*could not be retrieved", report, re.I)
    assert json.loads((tmp_path / "o" / "result.json").read_text())["status"] == "partial"
    assert run_cli(monkeypatch, "--drug", "clopidogrel") == 0
    assert "Drug Labels: NOT RETRIEVED" in capsys.readouterr().out


@pytest.mark.parametrize("error", [requests.ConnectionError("blocked"), requests.Timeout("slow"), 503])
def test_unreachable_api_is_a_failure_not_a_not_found(client, tmp_path, monkeypatch, capsys, error):
    """A blocked network raised a traceback and a 503 was reported as '(not found)'."""
    client.status = dict.fromkeys(SAVED, error)
    assert run_cli(monkeypatch, "--drug", "clopidogrel", "--output", str(tmp_path / "o")) == 1
    report = (tmp_path / "o" / "report.md").read_text()
    assert "(not found)" not in report and "lookup failed" in report.lower()
    result = json.loads((tmp_path / "o" / "result.json").read_text())
    assert result["status"] == "error" and result["data"]["drug_results"][0]["error"]
    assert run_cli(monkeypatch, "--drug", "clopidogrel") == 1
    assert "LOOKUP FAILED" in capsys.readouterr().out


def test_gene_and_drug_query_counts_each_record_once(client, tmp_path, monkeypatch):
    out = tmp_path / "o"
    assert run_cli(monkeypatch, "--gene", "CYP2D6", "--drug", "clopidogrel", "--output", str(out)) == 0
    summary = json.loads((out / "result.json").read_text())["summary"]
    assert (summary["annotations_found"], summary["guidelines_found"], summary["labels_found"]) == (15, 4, 5)
    with open(out / "tables" / "drug_labels.csv") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["query"] for r in rows} == {"CYP2D6", "clopidogrel"}


def test_result_records_source_and_skill_version(client, tmp_path, monkeypatch):
    out = tmp_path / "o"
    run_cli(monkeypatch, "--drug", "clopidogrel", "--output", str(out))
    result = json.loads((out / "result.json").read_text())
    assert result["datasets"][0]["namespace"] == "https://api.clinpgx.org"
    assert f"version: {result['version']}" in (SKILL / "SKILL.md").read_text()


def test_orf_gene_symbols_keep_their_hgnc_case():
    """HGNC writes the chromosome-ORF symbols with a lower-case 'orf', e.g. C9orf72 (HGNC:28337)."""
    assert clinpgx.normalise_symbol(" c9ORF72 ") == "C9orf72"
    assert clinpgx.normalise_symbol("cyp2d6") == "CYP2D6"


def test_unwritable_or_corrupt_cache_does_not_stop_a_lookup(client, tmp_path, monkeypatch):
    blocked = tmp_path / "file"
    blocked.write_text("")
    monkeypatch.undo()
    assert ClinPGxClient(blocked / "cache").use_cache is False
    good = ClinPGxClient(tmp_path / "c2")
    for junk in ("[]", "{", '{"_cached_at": null}', "\x00"):
        (good.cache_dir / "k.json").write_text(junk)
        assert good._get_cached("k") is None


@pytest.mark.parametrize("text,slot,want", [
    ("cpic gene lookup: what does CPIC say about CYP2C19", "gene_symbol", "CYP2C19"),
    ("ClinPGx FDA records for DPYD", "gene_symbol", "DPYD"),
    ("show the drug label for warfarin", "drug_name", "warfarin"),
    ("gene drug pairs for codeine", "drug_name", "codeine"),
    ("What does the drug labels say about capecitabine", "drug_name", "capecitabine"),
])
def test_intent_slots_pick_the_gene_or_drug_not_the_database_name(text, slot, want):
    for route in json.loads((SKILL / "INTENTS.json").read_text())["routes"]:
        spec = route["plan"][0].get("slots", {}).get(slot)
        if spec:
            match = re.search(spec["pattern"], text, re.I if spec["ignore_case"] else 0)
            assert match and match.group(1) == want


scalar = st.none() | st.text(max_size=8) | st.booleans() | st.integers()
named = st.lists(st.none() | st.fixed_dictionaries({}, optional={"name": scalar, "symbol": scalar}), max_size=3)


@settings(deadline=None)
@given(st.fixed_dictionaries({}, optional={
    "accessionId": scalar, "relatedChemicals": st.none() | named, "relatedGenes": st.none() | named,
    "location": st.none() | st.fixed_dictionaries({}, optional={"genes": st.none() | named, "displayName": scalar}),
    "levelOfEvidence": st.none() | scalar | st.just({"term": None}), "types": st.none() | st.lists(st.text(max_size=5)),
    "testing": st.none() | st.just({"term": None}), "source": scalar, "chr": st.none() | st.just({}), "name": scalar}))
def test_nulls_and_missing_fields_never_crash_or_print_none(record):
    """The API leaves out keys and sends nulls (EMA labels have no biomarkerStatus)."""
    for extract in (clinpgx.extract_annotation_row, clinpgx.extract_guideline_row,
                    clinpgx.extract_label_row, clinpgx.extract_gene_summary):
        assert not any(v is None or v == "None" and "None" not in str(record) for v in extract(record).values())
