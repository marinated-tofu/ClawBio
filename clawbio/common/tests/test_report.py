"""Tests for clawbio.common.report."""

import json
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, strategies as st

from clawbio.common.report import (
    Dataset,
    generate_report_header,
    normalise_datasets,
    skill_version,
    write_audit_log,
    write_result_json,
)


def test_write_audit_log_appends_jsonl_record(tmp_path):
    log_path = tmp_path / "audit.log"
    write_audit_log(
        skill="pharmgx",
        version="0.2.0",
        input_checksum="abc123",
        output_dir=str(tmp_path / "out"),
        log_path=log_path,
    )
    records = [json.loads(l) for l in log_path.read_text().splitlines()]
    assert len(records) == 1
    assert records[0]["skill"] == "pharmgx"
    assert records[0]["version"] == "0.2.0"
    assert records[0]["input_checksum"] == "abc123"
    assert "timestamp" in records[0]


def test_write_audit_log_appends_multiple_runs(tmp_path):
    log_path = tmp_path / "audit.log"
    write_audit_log(skill="pharmgx", version="0.2.0", input_checksum="aaa", output_dir="/tmp/a", log_path=log_path)
    write_audit_log(skill="gwas-prs", version="0.1.0", input_checksum="bbb", output_dir="/tmp/b", log_path=log_path)
    records = [json.loads(l) for l in log_path.read_text().splitlines()]
    assert len(records) == 2
    assert records[1]["skill"] == "gwas-prs"


def test_write_audit_log_creates_parent_dir(tmp_path):
    log_path = tmp_path / "nested" / "audit.log"
    write_audit_log(skill="pharmgx", version="0.2.0", input_checksum="x", output_dir="/tmp", log_path=log_path)
    assert log_path.exists()


def test_write_result_json_writes_datasets_as_lineage_entries(tmp_path):
    """Known answer: pharmgx's CPIC tables as recorded in CPIC_TABLES_CHECKED
    (api.cpicpgx.org checked 2026-10-05)."""
    write_result_json(
        output_dir=tmp_path,
        skill="pharmgx",
        version="0.2.0",
        summary={},
        data={},
        datasets=[Dataset("https://api.cpicpgx.org", "diplotype_phenotype", "2026-10-05")],
    )
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["datasets"] == [
        {"namespace": "https://api.cpicpgx.org", "name": "diplotype_phenotype", "version": "2026-10-05"}
    ]


def test_write_result_json_datasets_defaults_to_empty(tmp_path):
    write_result_json(
        output_dir=tmp_path,
        skill="pharmgx",
        version="0.2.0",
        summary={},
        data={},
    )
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["datasets"] == []


def test_write_result_json_writes_a_legacy_dict_unchanged(tmp_path):
    """dnasp, snp-phewas, pubmed-summariser and just-prs-mcp still pass {name: version}
    until each moves to Dataset in its own PR."""
    write_result_json(
        output_dir=tmp_path,
        skill="pubmed-summariser",
        version="0.1.0",
        summary={},
        data={},
        datasets={"literature": "PubMed"},
    )
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["datasets"] == {"literature": "PubMed"}


@pytest.mark.parametrize("field", ["namespace", "name", "version"])
def test_dataset_refuses_an_empty_field(field):
    values = {"namespace": "https://api.cpicpgx.org", "name": "t", "version": "2026-10-05", field: " "}
    with pytest.raises(ValueError, match=field):
        Dataset(**values)


def test_dataset_refuses_an_absolute_path_name():
    with pytest.raises(ValueError, match="relative"):
        Dataset("clawbio", "/Users/someone/panel.tsv", "abc123")


_datasets = st.builds(
    Dataset,
    st.sampled_from(["https://api.cpicpgx.org", "https://eutils.ncbi.nlm.nih.gov", "clawbio"]),
    st.sampled_from(["pubmed", "diplotype_phenotype", "skills/x/panel.tsv"]),
    st.sampled_from(["2026-10-05", "2026-08-07"]),
)


@given(st.lists(_datasets, max_size=6), st.randoms())
def test_written_datasets_do_not_depend_on_order_or_repeats(entries, rnd):
    shuffled = entries + entries[:2]
    rnd.shuffle(shuffled)
    assert normalise_datasets(shuffled) == normalise_datasets(entries)
    assert len(normalise_datasets(entries)) == len(set(entries))


def test_generate_report_header_includes_skill_version():
    result = generate_report_header(
        title="Test Report",
        skill_name="pharmgx",
        skill_version="1.2.3",
    )
    assert "**Version**: 1.2.3" in result


def test_generate_report_header_allows_an_omitted_skill_version():
    """`skill_version` is optional: 1a91430 gave it a default so existing
    callers kept working. This test asserted a TypeError instead, and CI ran
    no test under clawbio/common/tests/, so it was red on main unnoticed.
    Omitting the version still renders the header, with the Version line
    blank, so callers that can pass a version should."""
    result = generate_report_header(title="Test Report", skill_name="pharmgx")
    assert "# Test Report" in result
    assert "**Version**: \n" in result


def test_generate_report_header_includes_skill_name():
    result = generate_report_header(
        title="Test Report",
        skill_name="pharmgx",
        skill_version="0.1.0",
    )
    assert "**Skill**: pharmgx" in result
    assert "**Version**: 0.1.0" in result


def test_skill_version_delegates_to_the_skill_manifest(tmp_path):
    """Kept as the name skills call; reading lives in clawbio.common.skill_manifest."""
    (tmp_path / "SKILL.md").write_text("---\nname: demo\nmetadata:\n  version: 1.4.2\n---\n")
    (tmp_path / "core").mkdir()
    assert skill_version(tmp_path / "core" / "my_skill.py") == "1.4.2"


# ---------------------------------------------------------------------------
# Defect sweep: result.json must be JSON a strict reader accepts
# ---------------------------------------------------------------------------


def _strict_loads(text: str):
    """json.loads that refuses the bare NaN/Infinity/-Infinity extensions.

    RFC 8259 has no such literals: jq, Go, Rust serde and JSON.parse all refuse
    them, so a result.json carrying one is unreadable outside Python.
    """
    def _reject(constant: str):
        raise ValueError(f"bare {constant} in result.json")

    return json.loads(text, parse_constant=_reject)


def test_result_json_is_strict_json_when_a_score_is_nan(tmp_path):
    path = write_result_json(
        tmp_path, "probe", "0.1",
        summary={"score": float("nan")},
        data={"af": float("inf"), "delta": float("-inf")},
    )
    payload = _strict_loads(path.read_text())
    assert payload["summary"]["score"] is None
    assert payload["data"]["af"] is None
    assert payload["data"]["delta"] is None


def test_result_json_keeps_finite_numbers_exactly(tmp_path):
    path = write_result_json(
        tmp_path, "probe", "0.1",
        summary={"score": 0.1 + 0.2, "n": 7, "flag": True, "none": None},
        data={"nested": [{"af": 1e-9}, 2.5, "NaN"]},
    )
    payload = _strict_loads(path.read_text())
    assert payload["summary"] == {"score": 0.1 + 0.2, "n": 7, "flag": True, "none": None}
    assert payload["data"] == {"nested": [{"af": 1e-9}, 2.5, "NaN"]}


def test_result_json_sanitises_non_finite_inside_nested_containers(tmp_path):
    path = write_result_json(
        tmp_path, "probe", "0.1",
        summary={"rows": [{"af": float("nan")}, (1.0, float("inf"))]},
        data={"by_gene": {"CYP2D6": {"z": float("nan")}}},
    )
    payload = _strict_loads(path.read_text())
    assert payload["summary"]["rows"][0]["af"] is None
    assert payload["summary"]["rows"][1] == [1.0, None]
    assert payload["data"]["by_gene"]["CYP2D6"]["z"] is None


@given(
    st.dictionaries(
        st.text(min_size=1, max_size=8),
        st.one_of(
            st.floats(allow_nan=True, allow_infinity=True),
            st.integers(),
            st.text(max_size=8),
            st.lists(st.floats(allow_nan=True, allow_infinity=True), max_size=4),
        ),
        max_size=5,
    )
)
def test_result_json_is_always_strict_json(summary):
    with tempfile.TemporaryDirectory() as out:
        path = write_result_json(out, "probe", "0.1", summary=summary, data={})
        _strict_loads(path.read_text())
