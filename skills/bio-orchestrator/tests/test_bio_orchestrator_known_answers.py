"""Known-answer tests for bio-orchestrator.

The expected answers come from outside `orchestrator.py`:

* **`skills/` itself.** Every skill the routing table, the extension map or the keyword map
  names must exist as a directory under `skills/`. A route to a skill that is not in the
  repository cannot ever run, and the orchestrator is the only place a user finds out
  which skills there are.
* **`SKILL.md`'s own routing table.** Each row pairs a route with trigger examples in
  quotes. The table is the orchestrator's published contract, so each example must route
  to the skill in its row, and every skill the code can route to must appear in the table.
  Both halves matter: a missing row hides a working skill, and an extra row promises a
  route that does not exist.
* **Each named skill's own `SKILL.md` and CLI.** A chain the orchestrator documents must
  name skills that exist.

Nothing here needs the network: routing is pure keyword matching over strings.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILLS_ROOT = SKILL_DIR.parent
REPO_ROOT = SKILLS_ROOT.parent
for path in (str(SKILL_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import orchestrator as O  # noqa: E402

SKILL_MD = SKILL_DIR / "SKILL.md"
INSTALLED = {p.name for p in SKILLS_ROOT.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()}


def _routing_rows() -> list[tuple[str, list[str], list[str]]]:
    """(signal, routes, trigger examples) for each row of SKILL.md's routing table."""
    text = SKILL_MD.read_text()
    table = text[text.index("## Routing Table"):]
    table = table[: table.index("\n## ")]
    rows = []
    for line in table.splitlines():
        if not line.startswith("|") or line.startswith("|---") or "Route To" in line:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        signal, route_cell, trigger_cell = cells[0], cells[1], cells[2]
        routes = [r.strip().strip("`") for r in re.split(r"->|,", route_cell) if r.strip()]
        triggers = re.findall(r'"([^"]+)"', trigger_cell)
        rows.append((signal, routes, triggers))
    return rows


ROWS = _routing_rows()


def test_the_table_was_parsed():
    assert len(ROWS) > 10, ROWS


# ---------------------------------------------------------------------------
# Every route names a skill that exists
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("signal,routes,triggers", ROWS, ids=[r[0][:40] for r in ROWS])
def test_every_documented_route_names_an_installed_skill(signal, routes, triggers):
    """A row pointing at a skill that is not in the repository promises a route that can
    never run. The table named `mr-region-run`, which does not exist; the skill it meant
    is `mendelian-randomisation`."""
    for route in routes:
        assert route in INSTALLED, f"{signal!r} routes to {route!r}, which is not installed"


def test_every_skill_in_the_extension_map_is_installed():
    for ext, skill in O.EXTENSION_MAP.items():
        assert skill in INSTALLED, f"{ext} -> {skill}"


def test_every_skill_in_the_keyword_map_is_installed():
    for keyword, skill in O.KEYWORD_MAP.items():
        assert skill in INSTALLED, f"{keyword!r} -> {skill}"


#: Backticked hyphenated tokens in SKILL.md that are deliberately not skill names.
#: Anything else of that shape is treated as a route, and a route must be installed.
NOT_SKILL_NAMES = frozenset({
    "file-extension", "user-specified", "flock-llm", "rule-based", "chr-pos-ref-alt",
    "log2-fold-change", "use-rep", "list-skills", "mr-result-json", "no-probe",
    "all-outcomes", "dna-polymorphism",
    # population-genetics statistic names listed as dnasp keywords
    "mcdonald-kreitman", "fu-and-li", "fay-and-wu", "four-gamete", "site-frequency",
    "ka-ks", "dn-ds",
})


def test_the_chain_prose_names_only_installed_skills():
    """The Decision Process paragraph describes a chain by name. The names have to be
    real, or an agent following it runs nothing: the paragraph named `mr-region-run`,
    which is not in the repository - the skill it meant is `mendelian-randomisation` -
    and a `--mr-result-json` flag that locuscompare-region-render does not have."""
    text = SKILL_MD.read_text()
    for name in re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", text):
        if name in INSTALLED or "." in name or name.startswith("--") or name in NOT_SKILL_NAMES:
            continue
        pytest.fail(f"SKILL.md names {name!r}, which is not an installed skill")


# ---------------------------------------------------------------------------
# Every documented trigger example routes where the table says
# ---------------------------------------------------------------------------


TRIGGER_CASES = [
    (trigger, tuple(routes), signal)
    for signal, routes, triggers in ROWS
    for trigger in triggers
]


@pytest.mark.parametrize(
    "trigger,expected,signal", TRIGGER_CASES,
    ids=[t[0][:48] for t in TRIGGER_CASES],
)
def test_each_documented_trigger_routes_to_its_row(trigger, expected, signal):
    """The table's trigger examples are its promise to the user. Six gi-* rows listed
    trigger phrases that routed nowhere at all, and the MR row's example routed to
    `genome-compare` - a relative-matching skill - because "compare" is a keyword."""
    got = O.detect_skill_from_query(trigger)
    # A row may name several routes (alternatives, or a chain): landing on any of them is
    # the row's promise kept.
    assert got in expected, f"{trigger!r} (row {signal!r}) routed to {got!r}, not {expected}"


# ---------------------------------------------------------------------------
# Every routable skill is documented
# ---------------------------------------------------------------------------


def test_every_keyword_route_target_appears_in_the_routing_table():
    """A skill the orchestrator routes to but does not list is invisible: the table is
    where a user and an agent learn what exists. gwas-lookup, gwas-prs, methylation-clock,
    pharmgx-reporter, profile-report, genome-compare, flow-bio and just-prs-mcp were all
    reachable and all unlisted."""
    documented = {route for _, routes, _ in ROWS for route in routes}
    text = SKILL_MD.read_text()
    reachable = set(O.KEYWORD_MAP.values()) | set(O.EXTENSION_MAP.values())
    missing = sorted(s for s in reachable if s not in documented and f"`{s}`" not in text)
    assert not missing, f"reachable but undocumented: {missing}"


# ---------------------------------------------------------------------------
# Specific routes that were wrong
# ---------------------------------------------------------------------------


class TestKnownRoutes:
    @pytest.mark.parametrize("query", [
        "Compute MR and render locuscompare for SORT1 in liver eQTL vs LDL-C",
        "Wald-ratio MR for an eQTL x GWAS coloc",
        "Run a Mendelian randomisation for this exposure and outcome",
    ])
    def test_mendelian_randomisation_is_not_genome_compare(self, query):
        """genome-compare matches relatives' shared DNA (Corpasome, IBS segments). Sending
        an MR request there would answer a causal-inference question with a kinship tool."""
        assert O.detect_skill_from_query(query) != "genome-compare"

    @pytest.mark.parametrize("query,expected", [
        ("Look up rs3798220", "gwas-lookup"),
        ("GWAS lookup for rs429358", "gwas-lookup"),
        ("PheWAS for rs12740374 across UK Biobank and FinnGen", "snp-phewas"),
        ("Does rs12740374 replicate in MVP?", "snp-phewas"),
        ("Score population diversity", "equity-scorer"),
        ("Which Bioconductor package should I use?", "bioconductor-bridge"),
        ("Extract data from this figure", "data-extractor"),
        ("Compute Tajima's D on this alignment", "dnasp"),
        ("Find papers on Tajima's D", "lit-synthesizer"),
    ])
    def test_routes_that_must_not_drift(self, query, expected):
        assert O.detect_skill_from_query(query) == expected

    def test_an_empty_query_routes_nowhere(self):
        assert O.detect_skill_from_query("") is None

    def test_an_unrelated_query_routes_nowhere(self):
        """Returning None is the honest answer; a wrong route sends a user's data to the
        wrong tool."""
        assert O.detect_skill_from_query("what is the weather in Helsinki") is None


# ---------------------------------------------------------------------------
# File-type detection
# ---------------------------------------------------------------------------


class TestFileRouting:
    @pytest.mark.parametrize("name,expected", [
        ("sample.vcf", "equity-scorer"),
        ("sample.vcf.gz", "equity-scorer"),
        ("reads.fastq.gz", "seq-wrangler"),
        ("aln.bam", "seq-wrangler"),
        ("model.pdb", "struct-predictor"),
        ("counts.h5ad", "scrna-orchestrator"),
    ])
    def test_extension_routing(self, tmp_path, name, expected):
        path = tmp_path / name
        path.write_bytes(b"")
        assert O.detect_skill_from_file(path) == expected

    def test_an_unknown_extension_routes_nowhere(self, tmp_path):
        path = tmp_path / "notes.docx"
        path.write_bytes(b"")
        assert O.detect_skill_from_file(path) is None

    def test_the_extension_map_matches_the_one_in_skill_md(self):
        """SKILL.md prints EXTENSION_MAP as a Python literal. A reader trusts it, so it
        must not drift from the code."""
        text = SKILL_MD.read_text()
        block = re.search(r"EXTENSION_MAP = \{(.*?)\n\}", text, re.S)
        assert block, "SKILL.md no longer shows EXTENSION_MAP"
        documented = dict(re.findall(r'"(\.[^"]+)": "([^"]+)"', block.group(1)))
        for ext, skill in documented.items():
            assert O.EXTENSION_MAP.get(ext) == skill, (ext, skill, O.EXTENSION_MAP.get(ext))


# ---------------------------------------------------------------------------
# CLI and version
# ---------------------------------------------------------------------------


class TestContract:
    def test_the_version_in_the_code_matches_the_skill_md_frontmatter(self):
        import yaml

        text = SKILL_MD.read_text()
        front = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", text, re.S)[1])
        assert O.SKILL_VERSION == str(front["metadata"]["version"])
        source = (SKILL_DIR / "orchestrator.py").read_text()
        hard_coded = set(re.findall(r'version="([0-9.]+)"', source))
        assert not hard_coded, f"version hard-coded beside SKILL_VERSION: {hard_coded}"

    def test_a_skill_name_with_a_path_separator_is_refused(self):
        """SEC INT-002: a forced skill name is used to build a path."""
        source = (SKILL_DIR / "orchestrator.py").read_text()
        assert 'if "/" in args.skill' in source

    def test_list_skills_only_lists_installed_skills(self):
        for name in O.list_available_skills():
            assert name in INSTALLED, name


# ---------------------------------------------------------------------------
# The documented outputs
# ---------------------------------------------------------------------------


class TestOutputs:
    """SKILL.md says "Every analysis produces a report following this structure" and shows
    a Report Template; AGENTS.md Code Style / Output says a skill writes
    `<output_dir>/report.md` and returns a result.json. The orchestrator wrote
    analysis_log.md and result.json but never a report.md, so the template existed only on
    paper."""

    @pytest.fixture(scope="class")
    def demo_out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("bo") / "out"
        subprocess_run = __import__("subprocess").run
        proc = subprocess_run(
            [sys.executable, str(SKILL_DIR / "orchestrator.py"), "--demo",
             "--output", str(path)],
            capture_output=True, text=True, timeout=600,
        )
        assert proc.returncode == 0, proc.stderr[-2000:]
        return path

    def test_demo_writes_a_report_and_a_result(self, demo_out):
        """AGENTS.md Code Style: every skill CLI accepts --input, --output and --demo."""
        assert (demo_out / "report.md").is_file()
        assert (demo_out / "result.json").is_file()

    def test_the_demo_report_follows_the_documented_template(self, demo_out):
        text = (demo_out / "report.md").read_text()
        for heading in ("## Methods", "## Results", "## Reproducibility"):
            assert heading in text, heading

    def test_the_demo_report_carries_the_disclaimer(self, demo_out):
        import json as _json

        from clawbio.common.report import DISCLAIMER

        assert DISCLAIMER in " ".join((demo_out / "report.md").read_text().split())
        payload = _json.loads((demo_out / "result.json").read_text())
        assert payload["ok"] is True and payload["status"] == "ok"

    def test_the_demo_routes_every_example_query_in_skill_md(self, demo_out):
        """The Example Queries section is the skill's own worked list; the demo runs it, so
        a query that routes nowhere shows up here instead of in a user's session."""
        import json as _json

        payload = _json.loads((demo_out / "result.json").read_text())
        routed = payload["data"]["routes"]
        assert routed, payload
        unrouted = [r["query"] for r in routed if r["detected_skill"] is None]
        assert not unrouted, unrouted

    def test_routing_one_query_writes_a_report_too(self, tmp_path):
        out = tmp_path / "out"
        subprocess_run = __import__("subprocess").run
        proc = subprocess_run(
            [sys.executable, str(SKILL_DIR / "orchestrator.py"),
             "--input", "Look up rs3798220", "--output", str(out)],
            capture_output=True, text=True, timeout=600,
        )
        assert proc.returncode == 0, proc.stderr[-2000:]
        assert (out / "report.md").is_file()
        assert "gwas-lookup" in (out / "report.md").read_text()

    def test_a_query_that_routes_nowhere_is_recorded_as_a_failure(self, tmp_path):
        import json as _json

        out = tmp_path / "out"
        subprocess_run = __import__("subprocess").run
        proc = subprocess_run(
            [sys.executable, str(SKILL_DIR / "orchestrator.py"),
             "--input", "what is the weather in Helsinki", "--output", str(out)],
            capture_output=True, text=True, timeout=600,
        )
        assert proc.returncode == 1
        payload = _json.loads((out / "result.json").read_text())
        assert payload["ok"] is False and payload["status"] == "error"
