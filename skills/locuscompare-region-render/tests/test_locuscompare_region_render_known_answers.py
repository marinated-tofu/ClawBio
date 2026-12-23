"""Known-answer and property tests for locuscompare-region-render.

Expected values come from outside the implementation:

* **The ClawBio contract in AGENTS.md.** Safety Boundaries item 2: *every* report must
  include the sentence "ClawBio is a research and educational tool. It is not a medical
  device and does not provide clinical diagnoses. Consult a healthcare professional before
  making any medical decisions." Code Style / Output: a skill writes
  `<output_dir>/report.md` and returns a `result.json` with structured findings, and
  neither may contain the absolute path of an input.
* **The skill's own published contract** in `skills/locuscompare-region-render/SKILL.md`:
  the commands it documents must run, and a command it documents as offline must not need
  the network.
* **The bundled synthetic demo** `examples/01_synthetic_demo/`: 200 variants, of which
  exactly one is palindromic, so a correct join reports `n_pairs = 200` and
  `n_palindromic_excluded = 1`. Those two numbers are read back out of the fixture rather
  than hard-coded, so the fixture stays the authority.
* **Palindromic (strand-ambiguous) SNPs** are the pairs A/T and C/G, the standard
  definition: each allele is the other's reverse complement, so the strand cannot be
  recovered from the alleles.

eQTL Catalogue, the GWAS Catalog and Ensembl are unreachable from the test environment, so
every test here runs against the bundled synthetic demo.
"""

from __future__ import annotations

import csv
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parents[1]
for path in (str(SKILL_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import cli  # noqa: E402

DEMO_DIR = SKILL_DIR / "examples" / "01_synthetic_demo"
OFFLINE_DEMO = "01_synthetic_demo"
DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device and does not "
    "provide clinical diagnoses. Consult a healthcare professional before making any "
    "medical decisions."
)
PALINDROMIC = {("A", "T"), ("T", "A"), ("C", "G"), ("G", "C")}


def _fixture_counts() -> tuple[int, int]:
    """(variants shared by both slices, palindromic ones among them), from the fixture."""
    def read(name):
        with (DEMO_DIR / name).open() as handle:
            return {r["variant_id"]: r for r in csv.DictReader(handle, delimiter="\t")}

    exposure, outcome = read("exposure.tsv"), read("outcome.tsv")
    shared = sorted(set(exposure) & set(outcome))
    palindromic = 0
    for vid in shared:
        parts = vid.split("_")
        if len(parts) == 4 and (parts[2].upper(), parts[3].upper()) in PALINDROMIC:
            palindromic += 1
    return len(shared), palindromic


# ---------------------------------------------------------------------------
# The documented entry point must run
# ---------------------------------------------------------------------------


class TestDocumentedEntryPoint:
    def test_skill_md_documents_a_module_that_runs(self, tmp_path):
        """SKILL.md's CLI Reference runs
        `python skills/locuscompare-region-render/locuscompare_region_render.py --demo ...`.
        That module had no `__main__` block, so the documented command imported it,
        printed nothing, wrote nothing and exited 0 - a silent no-op that looks like a
        successful render."""
        out = tmp_path / "out"
        proc = subprocess.run(
            [sys.executable, str(SKILL_DIR / "locuscompare_region_render.py"),
             "--demo", OFFLINE_DEMO, "--output", str(out)],
            capture_output=True, text=True, timeout=900,
        )
        assert proc.returncode == 0, proc.stderr[-2000:]
        assert (out / "report.md").is_file()

    def test_the_module_rejects_a_bad_argument_rather_than_exiting_zero(self, tmp_path):
        proc = subprocess.run(
            [sys.executable, str(SKILL_DIR / "locuscompare_region_render.py")],
            capture_output=True, text=True, timeout=300,
        )
        assert proc.returncode != 0

    def test_every_command_in_skill_md_names_a_file_that_exists(self):
        text = (SKILL_DIR / "SKILL.md").read_text()
        for match in re.finditer(r"python (skills/locuscompare-region-render/[\w./-]+)", text):
            assert (REPO_ROOT / match.group(1)).is_file(), match.group(1)


class TestDemoClaims:
    def test_an_offline_demo_exists_and_skill_md_names_it(self):
        """A reader following SKILL.md on a machine with no network must be told which
        demo renders offline. Bare `--demo` resolves to the eQTL Catalogue x GWAS Catalog
        demo, which fetches over the network and fails without it."""
        assert (DEMO_DIR / "config.json").is_file()
        text = (SKILL_DIR / "SKILL.md").read_text()
        offline_claim = re.search(r"--demo\s+01_synthetic_demo", text)
        assert offline_claim, "SKILL.md must name the offline demo in its CLI reference"

    def test_bare_demo_is_not_described_as_offline(self):
        """`--demo` with no name picks 02_eqtl_catalogue_x_gwas_catalog, which needs the
        network, so the CLI reference must not present bare --demo as the offline one."""
        text = (SKILL_DIR / "SKILL.md").read_text()
        block = text[text.index("## CLI Reference"):text.index("## CLI Reference") + 900]
        offline_lines = [line for line in block.splitlines() if "offline" in line.lower()]
        for line in offline_lines:
            idx = block.index(line)
            following = block[idx:idx + 400]
            assert "01_synthetic_demo" in following, line

    def test_the_default_demo_is_still_the_documented_one(self):
        """Pinned so a fix to the offline claim does not quietly move the default."""
        assert cli._resolve_demo_path("__default__").parent.name == (
            "02_eqtl_catalogue_x_gwas_catalog")

    def test_an_unknown_demo_name_is_an_error_not_a_default(self, tmp_path, capsys):
        assert cli.main(["--demo", "no_such_demo", "--output", str(tmp_path / "o")]) == 2
        assert "no_such_demo" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Offline demo outputs
# ---------------------------------------------------------------------------


class TestOfflineDemoOutputs:
    @pytest.fixture(scope="class")
    def out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("lc") / "out"
        assert cli.main(["--demo", OFFLINE_DEMO, "--output", str(path)]) == 0
        return path

    def test_every_promised_file_exists(self, out):
        for name in (
            "report.md",
            "result.json",
            "manifest.yaml",
            "reproducibility/commands.sh",
            "reproducibility/environment.yml",
            "reproducibility/checksums.sha256",
        ):
            assert (out / name).is_file(), name
        assert list(out.glob("*_full_locuscompare.png")), "the 4-panel PNG is the output"

    def test_the_report_carries_the_clawbio_disclaimer(self, out):
        """AGENTS.md Safety Boundaries 2: every report, with no exception for a figure
        skill. A regional colocalization plot is read as evidence about a disease locus."""
        assert DISCLAIMER in " ".join((out / "report.md").read_text().split())

    def test_result_json_is_written_with_the_structured_findings(self, out):
        """AGENTS.md Code Style / Output: a skill returns a result.json with structured
        findings. This skill wrote only manifest.yaml, so no downstream caller could read
        its result the way it reads every other skill's."""
        payload = json.loads((out / "result.json").read_text())
        assert payload["skill"]
        assert payload["summary"]["lead_variant_id"] == "1_500000_A_T"
        assert payload["summary"]["n_pairs"] == _fixture_counts()[0]
        assert payload["summary"]["n_palindromic_excluded"] == _fixture_counts()[1]

    def test_result_json_says_the_run_succeeded(self, out):
        payload = json.loads((out / "result.json").read_text())
        assert payload.get("ok") is True
        assert payload.get("status") == "ok"

    def test_the_join_counts_match_the_fixture(self, out):
        """200 variants are in both slices and exactly one of them is palindromic."""
        n_shared, n_palindromic = _fixture_counts()
        manifest = yaml.safe_load((out / "manifest.yaml").read_text())
        assert manifest["n_pairs"] == n_shared
        assert manifest["n_palindromic_excluded"] == n_palindromic

    def test_the_report_states_both_counts(self, out):
        n_shared, n_palindromic = _fixture_counts()
        text = (out / "report.md").read_text()
        assert str(n_shared) in text and str(n_palindromic) in text

    def test_no_absolute_input_path_in_the_report_or_result(self, out):
        for name in ("report.md", "result.json"):
            text = (out / name).read_text()
            assert str(SKILL_DIR) not in text, name
            assert str(out) not in text, name

    def test_the_report_names_the_plot_it_wrote(self, out):
        text = (out / "report.md").read_text()
        plot = next(out.glob("*_full_locuscompare.png"))
        assert plot.name in text

    def test_the_manifest_version_matches_the_skill_md_frontmatter(self, out):
        text = (SKILL_DIR / "SKILL.md").read_text()
        front = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", text, re.S)[1])
        manifest = yaml.safe_load((out / "manifest.yaml").read_text())
        assert str(manifest["version"]) == str(front["metadata"]["version"])

    def test_a_prefetched_side_is_recorded_as_prefetched(self, out):
        """SKILL.md: "A pre-fetched side is recorded as `prefetched` in the manifest and
        its caption names no upstream source."
        """
        block = yaml.safe_load((out / "manifest.yaml").read_text())["render_block"]
        assert block["exposure_source"] == "prefetched"
        assert block["outcome_source"] == "prefetched"

    def test_the_synthetic_ld_panel_is_labelled_synthetic(self, out):
        """A synthetic LD matrix must never be presented as a 1000 Genomes panel: the r2
        colouring is the plot's main claim about shared causality."""
        block = yaml.safe_load((out / "manifest.yaml").read_text())["render_block"]
        assert block["ld_panel"] == "synthetic"

    def test_checksums_cover_every_output(self, out):
        listed = {
            line.split(maxsplit=1)[1].strip()
            for line in (out / "reproducibility" / "checksums.sha256").read_text().splitlines()
            if line.strip()
        }
        for name in ("report.md", "result.json", "manifest.yaml"):
            assert any(name in entry for entry in listed), (name, sorted(listed))


# ---------------------------------------------------------------------------
# Error paths
# ---------------------------------------------------------------------------


class TestErrorPaths:
    def test_no_input_and_no_demo_is_refused(self, tmp_path):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--output", str(tmp_path / "o")])
        assert exc.value.code == 2

    def test_a_missing_output_is_refused(self):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--demo", OFFLINE_DEMO])
        assert exc.value.code == 2

    def test_list_demos_needs_no_output_and_names_the_offline_one(self, capsys):
        assert cli.main(["--list-demos"]) == 0
        out = capsys.readouterr().out
        assert OFFLINE_DEMO in out

    def test_list_demos_says_which_demos_need_the_network(self, capsys):
        """Nine demos are listed and only one renders offline; a reader with no network
        cannot tell which to pick from the names alone."""
        assert cli.main(["--list-demos"]) == 0
        out = capsys.readouterr().out
        assert re.search(r"offline|no network", out, re.I), out

    def test_a_config_that_is_not_a_mapping_is_refused(self, tmp_path):
        bad = tmp_path / "bad.yaml"
        bad.write_text("- just\n- a list\n")
        assert cli.main(["--input", str(bad), "--output", str(tmp_path / "o")]) == 2
