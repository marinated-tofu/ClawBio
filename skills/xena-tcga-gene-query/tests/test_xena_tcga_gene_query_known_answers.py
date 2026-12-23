"""Known-answer, property and error-path tests for xena-tcga-gene-query. No test contacts the service.

A local HTTP server plays the service, so the real request, parsing and fallback code runs.
"""

from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

import query_tcga_api as q  # noqa: E402


def diff(**changes) -> dict:
    base = {
        "gene": "EGFR", "gene_input": None, "cancer": "LUAD", "cancer_full_name": "Lung adenocarcinoma",
        "tumor": {"n": 510, "mean": 5.0}, "normal": {"n": 58, "mean": 3.0}, "log2_fold_change": 2.0, "p_value": 1e-20,
    }  # fmt: skip
    return {**base, **changes}


def survival(**endpoint) -> dict:
    base = {
        "n_total": 500, "n_events": 180,
        "median_cutoff": {"p_value": 0.01, "high_n": 250, "low_n": 250, "high_events": 70, "low_events": 110},
        "optimal_cutoff": {"p_value": 0.001},
    }  # fmt: skip
    return {"gene": "EGFR", "cancer": "LUAD", "cancer_full_name": "Lung adenocarcinoma", "survival": {"OS": {**base, **endpoint}}}


@pytest.fixture
def service():
    """Start servers that answer with a given body and record what they were sent."""
    servers = []

    def start(body, status: int = 200):
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append((self.path, self.headers.get("X-API-Key")))
                raw = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(status)
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *_):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}/", seen

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def ask(url: str, *args: str) -> int:
    return q.main(["--base-url", url, *args])


EGFR = ("diff-expr", "--gene", "EGFR", "--cancer", "LUAD")


# --- the service fails: nothing may be reported ------------------------------------


@pytest.mark.parametrize(
    ("body", "status", "message"),
    [
        (b"<html>Bad gateway</html>", 502, "HTTP 502"),
        (b"<html>Welcome</html>", 200, "not JSON"),
        ({"error": "dataset missing"}, 200, "dataset missing"),
        ({"gene": "EGFR", "cancer": "LUAD"}, 200, "no log2_fold_change, p_value"),
        (diff(gene="KRAS"), 200, "answered for KRAS"),
        (diff(cancer="LUSC"), 200, "answered for LUSC"),
        (diff(p_value=1.7), 200, "impossible p_value"),
    ],
)
def test_bad_answers_stop_the_run_and_write_nothing(service, tmp_path, body, status, message):
    url, _ = service(body, status)
    with pytest.raises(SystemExit) as error:
        ask(url, *EGFR, "--output", str(tmp_path / "out"))
    assert message in str(error.value) and "No result was retrieved" in str(error.value)
    assert not (tmp_path / "out").exists()


def test_unreachable_service_is_named(tmp_path):
    with pytest.raises(SystemExit, match="No result was retrieved"):
        ask("http://127.0.0.1:1/", *EGFR, "--output", str(tmp_path / "out"))
    assert not (tmp_path / "out").exists()


def test_second_public_address_is_used_and_recorded_without_the_key(service, tmp_path, monkeypatch):
    first, _ = service(b"down", 503)
    second, seen = service(diff())
    monkeypatch.setattr(q, "PUBLIC_BASE_URLS", (first, second))
    ask(first, *EGFR, "--output", str(tmp_path / "out"), "--api-key", "secret")
    assert json.loads((tmp_path / "out" / "reproducibility" / "run.json").read_text())["base_url"] == second
    assert seen == [("/api/v1/diff-expr?gene=EGFR&cancer=LUAD", None)]


def test_an_address_given_by_the_user_has_no_fallback(service, monkeypatch):
    mine, _ = service(b"down", 503)
    public, seen = service(diff())
    monkeypatch.setattr(q, "PUBLIC_BASE_URLS", (public, public))
    with pytest.raises(SystemExit):
        ask(mine, *EGFR)
    assert seen == []


# --- queries that cannot be right are never sent -------------------------------------


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("diff-expr", "--gene", "EGFR", "--cancer", "lung cancer"), "LUAD.*LUSC"),
        (("diff-expr", "--gene", "EGFR", "--cancer", "XXXX"), "not a TCGA code"),
        (("diff-expr", "--gene", "EGFR,KRAS", "--cancer", "LUAD"), "not one gene symbol"),
        (("corr", "--gene", "EGFR", "--gene2", "egfr", "--cancer", "LUAD"), "two different genes"),
    ],
)
def test_impossible_queries_are_refused(service, args, message):
    url, seen = service(diff())
    with pytest.raises(SystemExit, match=message):
        ask(url, *args)
    assert seen == []


@given(st.sampled_from(sorted(q.known_cancers())), st.booleans())
def test_every_listed_code_is_accepted_in_any_case(code, lower):
    args = q.build_parser().parse_args(["survival", "--gene", "TP53", "--cancer", code.lower() if lower else code])
    q.check_query(args)
    assert args.cancer == code


def test_code_table_has_the_33_tcga_cancers():
    """TCGA profiled 33 cancer types (Liu et al. 2018, Cell 173:400). The table also lists LCML and three non-cancer codes."""
    assert len(set(q.known_cancers()) - {"LCML", "CNTL", "FPPP", "MISC"}) == 33


def test_documented_option_order_works(service, capsys):
    """SKILL.md showed --json and --base-url after the task. Version 0.1.0 answered "unrecognized arguments"."""
    url, _ = service(diff())
    assert q.main([*EGFR, "--base-url", url, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["gene"] == "EGFR"


# --- what the report says ---------------------------------------------------------------


def report(service, tmp_path, body, *args) -> str:
    url, _ = service(body)
    ask(url, *args, "--output", str(tmp_path / "out"))
    return (tmp_path / "out" / "report.md").read_text()


def test_all_cancers_are_listed(service, tmp_path):
    """The table stopped at 20 rows without saying so."""
    rows = [{"cancer": code, "cancer_full_name": name, "tumor_n": 1, "normal_n": 0} for code, name in q.known_cancers().items()]
    text = report(service, tmp_path, {"count": len(rows), "cancers": rows}, "cancers")
    assert all(f"| {row['cancer']} |" in text for row in rows)


def test_survival_shows_which_group_did_worse(service, tmp_path):
    """70 of 250 events with high expression and 110 of 250 with low. The p-value alone hides that high expression did better."""
    text = report(service, tmp_path, survival(), "survival", "--gene", "EGFR", "--cancer", "LUAD")
    assert "high 70/250, low 110/250: more with low expression" in text


def test_few_events_and_unsuitable_endpoint_are_called_out():
    """Liu et al. 2018 advise against overall survival for prostate cancer in TCGA, which has very few deaths."""
    notes = " ".join(q.cautions("survival", {**survival(n_events=10), "cancer": "PRAD"}))
    assert "only 10 events" in notes and "not a recommended endpoint for PRAD" in notes


def test_zero_p_value_is_not_printed_as_zero(service, tmp_path):
    assert "| Mann-Whitney p | <1e-300 |" in report(service, tmp_path, diff(p_value=0.0), *EGFR)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"tumor": {"n": 500, "mean": -4.0}, "normal": {"n": 59, "mean": -9.0}, "log2_fold_change": 5.0}, "barely expressed"),
        ({"tumor": {"n": 500, "mean": 5.1}, "normal": {"n": 59, "mean": 5.0}, "log2_fold_change": 0.1, "p_value": 0.001}, "1.07-fold"),
        ({"normal": {"n": 3, "mean": 3.0}}, "Only 3 normal samples"),
        ({"log2_fold_change": -2.0}, "does not equal"),
    ],
)
def test_cautions_come_from_the_numbers(change, expected):
    """Mean -4 on log2(TPM + 0.001) is 2^-4 = 0.06 TPM. A log2 difference of 0.1 is 2^0.1 = 1.07-fold."""
    assert expected in " ".join(q.cautions("diff-expr", diff(**change)))


def test_strong_result_gets_no_caution():
    assert q.cautions("diff-expr", diff()) == []


def test_alias_is_shown_for_survival(service, tmp_path):
    body = {**survival(), "gene": "ERBB2", "gene_input": "HER2", "cancer": "BRCA"}
    assert "HER2 -> ERBB2" in report(service, tmp_path, body, "survival", "--gene", "HER2", "--cancer", "BRCA")


# --- files ---------------------------------------------------------------------------------


def test_second_query_does_not_overwrite_the_first(service, tmp_path):
    """A question about expression and survival takes two queries. In one folder the second replaced the first."""
    url, _ = service(diff())
    out = str(tmp_path / "out")
    ask(url, *EGFR, "--output", out)
    ask(url, *EGFR, "--output", out)  # the same query is a replay
    with pytest.raises(SystemExit, match="one new folder per query"):
        ask(url, "survival", "--gene", "EGFR", "--cancer", "LUAD", "--output", out)


def test_demo_is_marked_as_made_up(tmp_path, capsys):
    q.main(["--demo", "--output", str(tmp_path / "out")])
    assert json.loads((tmp_path / "out" / "result.json").read_text())["synthetic"] is True
    assert "made up" in capsys.readouterr().out
