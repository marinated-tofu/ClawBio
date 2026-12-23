"""Known-answer and property tests for gwas-lookup.

Expected values come from outside the implementation:

* **Genome-wide significance** is p < 5 x 10^-8, the standard threshold this
  skill's report states in its Methods section and the one the GWAS Catalog
  applies. An association at or below it is significant; one above it is not,
  whatever else is true of it.
* **p-value encodings.** The GWAS Catalog REST API reports a p-value as a
  mantissa and an exponent (``pvalue_mantissa``, ``pvalue_exponent``), so
  p = mantissa x 10^exponent. PheWeb-family APIs (UKB-TOPMed, FinnGen, Biobank
  Japan) report either ``pval`` or ``mlogp``, which is -log10(p), so
  p = 10^-mlogp. Each conversion below is checked against arithmetic done by hand.
* **Coordinate builds.** Biobank Japan's PheWeb serves GRCh37; every other
  source here serves GRCh38. The skill's own "Databases Queried" table says so.
* The ClawBio contract in AGENTS.md: `--input`/`--output`/`--demo`, the medical
  disclaimer in every report, a `result.json` envelope, and no absolute input
  path in a report.
* The skill's own published contract in ``skills/gwas-lookup/SKILL.md``.

The nine services are unreachable from the test environment, so nothing here
asserts a live value. Where a real response is needed, the fixtures already in
``tests/fixtures/`` are used.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parents[1]
for path in (str(SKILL_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import gwas_lookup as cli  # noqa: E402
from gwas_lookup_core.normalise import (  # noqa: E402
    GWS_THRESHOLD,
    _compute_pval,
    _sort_by_pval,
    merge_all,
    merge_gwas,
)
from gwas_lookup_core.report import generate_markdown  # noqa: E402

DEMO_DATA = json.loads(cli.DEMO_DATA_PATH.read_text())
DISCLAIMER_FRAGMENT = "not a medical device"


# ---------------------------------------------------------------------------
# p-value decoding
# ---------------------------------------------------------------------------


class TestPvalueDecoding:
    def test_a_plain_pvalue_is_used_as_given(self):
        assert _compute_pval({"pval": 1e-12}) == pytest.approx(1e-12)
        assert _compute_pval({"pvalue": 3.4e-9}) == pytest.approx(3.4e-9)

    def test_mantissa_and_exponent_multiply(self):
        """GWAS Catalog: p = mantissa x 10^exponent. 2 x 10^-38."""
        got = _compute_pval({"pvalue_mantissa": 2, "pvalue_exponent": -38})
        assert got == pytest.approx(2e-38)

    def test_minus_log10_is_exponentiated_not_multiplied(self):
        """PheWeb reports mlogp = -log10(p). mlogp 45 is p = 1e-45.

        Reading an mlogp as a mantissa and multiplying by 10^exponent gives
        4.5e-44 instead, a 45-fold error in the wrong direction, and with no
        exponent alongside it the p-value came out missing altogether - so a
        genome-wide significant association was reported as not significant and
        sorted to the bottom of the table.
        """
        assert _compute_pval({"mlogp": 45}) == pytest.approx(1e-45)
        assert _compute_pval({"pvalue_mlog10": 7.3}) == pytest.approx(10 ** -7.3)

    def test_a_zero_pvalue_is_a_value_not_a_gap(self):
        """Several summary-statistics pipelines emit p = 0 when the double
        underflows. `entry.get("pval") or entry.get("pvalue")` treated that as
        absent, so the single most significant association in a scan fell through
        to the mantissa path, came back as missing, sorted last and lost its
        significance flag."""
        assert _compute_pval({"pval": 0.0}) == 0.0
        assert _compute_pval({"pval": 0.0, "pvalue": 0.5}) == 0.0

    def test_an_unusable_entry_stays_missing(self):
        assert _compute_pval({}) is None
        assert _compute_pval({"pval": "not a number"}) is None

    def test_a_plain_pvalue_wins_over_a_derived_one(self):
        got = _compute_pval({"pval": 1e-20, "pvalue_mantissa": 5, "pvalue_exponent": -3})
        assert got == pytest.approx(1e-20)


class TestSignificanceFlag:
    """p < 5e-8 is genome-wide significant; p >= 5e-8 is not."""

    def test_threshold_constant(self):
        assert GWS_THRESHOLD == 5e-8

    @pytest.mark.parametrize(
        "pval,significant",
        [(1e-45, True), (4.9e-8, True), (5e-8, False), (5.1e-8, False), (0.0, True), (1.0, False)],
    )
    def test_flag_at_the_boundary(self, pval, significant):
        catalog = {
            "status": "ok",
            "associations": [{"trait": "synthetic trait", "pval": pval, "study_accession": "GCST000000"}],
        }
        merged = merge_gwas(catalog, {})
        assert merged[0]["genome_wide_significant"] is significant

    def test_a_missing_pvalue_is_not_significant(self):
        catalog = {"status": "ok", "associations": [{"trait": "synthetic trait"}]}
        assert merge_gwas(catalog, {})[0]["genome_wide_significant"] is False


class TestSorting:
    def test_most_significant_first(self):
        items = [{"pval": 1e-3}, {"pval": 1e-30}, {"pval": None}, {"pval": 1e-9}]
        assert [item["pval"] for item in _sort_by_pval(items)] == [1e-30, 1e-9, 1e-3, None]

    def test_a_zero_pvalue_sorts_first(self):
        items = [{"pval": 1e-30}, {"pval": 0.0}]
        assert _sort_by_pval(items)[0]["pval"] == 0.0


# ---------------------------------------------------------------------------
# Every source failing must not read as a variant with no associations
# ---------------------------------------------------------------------------


class TestEverySourceFailing:
    """"0 GWAS associations" because six APIs were down and "0 GWAS
    associations" because the variant has none lead to opposite conclusions
    about a variant, and the top of the report showed the same number for both."""

    @pytest.fixture(scope="class")
    def dead(self):
        return {
            name: {"source": name, "status": "error", "message": "connection refused"}
            for name in cli.ALL_API_NAMES
        }

    def test_merge_marks_the_run_as_having_no_usable_source(self, dead):
        merged = merge_all(dead)
        assert merged["summary"]["sources_ok"] == 0
        assert merged["summary"]["sources_failed"] == len(cli.ALL_API_NAMES)
        assert merged["summary"]["any_source_ok"] is False

    def test_report_opens_with_a_banner(self, dead):
        head = generate_markdown({"rsid": "rs0000000"}, merge_all(dead)).split("## ")[0]
        assert "0 of 6" in head or "no source" in head.lower()
        assert "not" in head.lower() and "absence" in head.lower()

    def test_report_does_not_claim_zero_associations_without_the_caveat(self, dead):
        report = generate_markdown({"rsid": "rs0000000"}, merge_all(dead))
        heading = [line for line in report.splitlines() if line.startswith("## GWAS Associations")]
        assert heading, report[:400]
        assert "no source could be reached" in heading[0].lower() or "0 total" not in heading[0]

    def test_result_json_says_the_run_failed(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            cli, "API_DISPATCHERS",
            {name: (lambda *a, _n=name, **k: (_n, {"source": _n, "status": "error",
                                                   "message": "connection refused"}))
             for name in cli.ALL_API_NAMES},
        )
        monkeypatch.setattr(
            "gwas_lookup_core.resolve.resolve_variant",
            lambda *a, **k: {"rsid": "rs0000000", "chr": "1", "pos_grch38": 1,
                             "ref": "A", "alt": "G", "alt_alleles": ["G"]},
        )
        out = tmp_path / "out"
        cli.run_lookup("rs0000000", out, make_figures=False, use_cache=False)
        payload = json.loads((out / "result.json").read_text())
        assert payload["ok"] is False
        assert payload["status"] == "error"

    def test_a_partially_successful_run_is_degraded_not_failed(self, dead):
        partial = dict(dead)
        partial["gwas_catalog"] = {"source": "gwas_catalog", "status": "ok", "associations": []}
        summary = merge_all(partial)["summary"]
        assert summary["sources_ok"] == 1
        assert summary["any_source_ok"] is True


# ---------------------------------------------------------------------------
# Multi-allelic sites
# ---------------------------------------------------------------------------


class TestMultiAllelicSites:
    """A tri-allelic rsID has more than one ALT. The lookup builds every
    downstream query from the first one, so the report answers for one allele
    while being titled with the rsID."""

    def test_unqueried_alternate_alleles_are_recorded(self, monkeypatch):
        monkeypatch.setattr(
            "gwas_lookup_api.ensembl.get_variant_info",
            lambda *a, **k: {
                "source": "ensembl_variation", "status": "ok", "chr": "1",
                "pos_grch38": 1000, "pos_grch37": 900, "ref_allele": "A",
                "alt_alleles": ["G", "T"], "allele_string": "A/G/T",
                "var_class": "SNP", "populations": [],
            },
        )
        monkeypatch.setattr("gwas_lookup_api.ensembl.get_vep_annotation",
                            lambda *a, **k: {"status": "ok", "consequences": []})
        from gwas_lookup_core.resolve import resolve_variant

        variant = resolve_variant("rs0000001", use_cache=False)
        assert variant["alt"] == "G"
        assert variant["alt_alleles_not_queried"] == ["T"]
        assert variant["multi_allelic"] is True

    def test_a_biallelic_site_records_nothing_extra(self, monkeypatch):
        monkeypatch.setattr(
            "gwas_lookup_api.ensembl.get_variant_info",
            lambda *a, **k: {
                "source": "ensembl_variation", "status": "ok", "chr": "1",
                "pos_grch38": 1000, "ref_allele": "A", "alt_alleles": ["G"],
                "allele_string": "A/G", "var_class": "SNP", "populations": [],
            },
        )
        monkeypatch.setattr("gwas_lookup_api.ensembl.get_vep_annotation",
                            lambda *a, **k: {"status": "ok", "consequences": []})
        from gwas_lookup_core.resolve import resolve_variant

        variant = resolve_variant("rs0000002", use_cache=False)
        assert variant["alt_alleles_not_queried"] == []
        assert variant["multi_allelic"] is False

    def test_the_report_says_which_allele_was_queried(self):
        variant = {
            "rsid": "rs0000001", "chr": "1", "pos_grch38": 1000, "ref": "A", "alt": "G",
            "allele_string": "A/G/T", "alt_alleles": ["G", "T"],
            "alt_alleles_not_queried": ["T"], "multi_allelic": True,
        }
        report = generate_markdown(variant, merge_all({}))
        assert "A>G" in report or "A/G" in report
        assert "T" in report
        assert "multi-allelic" in report.lower()


# ---------------------------------------------------------------------------
# Build mismatch
# ---------------------------------------------------------------------------


class TestGenomeBuilds:
    """Biobank Japan's PheWeb is GRCh37; the rest are GRCh38. Querying BBJ with
    a GRCh38 position returns a different locus, or nothing."""

    def test_bbj_is_skipped_without_grch37_coordinates(self):
        """The main Ensembl REST service serves GRCh38, so pos_grch37 is often
        absent. BBJ must then be reported as skipped with the reason, not
        queried with the GRCh38 position."""
        name, result = cli._fetch_pheweb_bbj(
            "rs0000001",
            {"chr": "1", "pos_grch38": 1000, "pos_grch37": None, "ref": "A", "alt": "G"},
            None, False, 100,
        )
        assert name == "pheweb_bbj"
        assert result["status"] == "skipped"
        assert "GRCh37" in result["message"]

    def test_bbj_uses_the_grch37_position(self, monkeypatch):
        seen = {}

        def capture(chrom, pos, ref, alt, **kwargs):
            seen.update(chr=chrom, pos=pos)
            return {"source": "pheweb_bbj", "status": "ok", "associations": []}

        monkeypatch.setattr("gwas_lookup_api.pheweb_bbj.get_phewas", capture)
        cli._fetch_pheweb_bbj(
            "rs0000001",
            {"chr": "1", "pos_grch38": 1000, "pos_grch37": 900, "ref": "A", "alt": "G"},
            None, False, 100,
        )
        assert seen["pos"] == 900

    def test_the_other_sources_use_the_grch38_position(self, monkeypatch):
        for module, fetcher in (
            ("gwas_lookup_api.pheweb_ukb.get_phewas", cli._fetch_pheweb_ukb),
            ("gwas_lookup_api.finngen.get_phewas", cli._fetch_finngen),
            ("gwas_lookup_api.gtex.get_eqtls", cli._fetch_gtex),
        ):
            seen = {}

            def capture(chrom, pos, ref, alt, _seen=seen, **kwargs):
                _seen.update(pos=pos)
                return {"status": "ok"}

            monkeypatch.setattr(module, capture)
            fetcher("rs0000001",
                    {"chr": "1", "pos_grch38": 1000, "pos_grch37": 900, "ref": "A", "alt": "G"},
                    None, False, 100)
            assert seen["pos"] == 1000, module


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class TestCli:
    def test_demo_with_a_different_rsid_is_refused(self, tmp_path, capsys):
        """`--demo --rsid rs429358` loaded the pre-fetched rs3798220 bundle and
        then titled the report, and the result.json summary, with rs429358: a
        complete, confident report about the wrong variant."""
        code = cli.main(["--demo", "--rsid", "rs429358", "--output", str(tmp_path / "out")])
        assert code == 2
        err = capsys.readouterr().err
        assert "rs3798220" in err and "rs429358" in err

    def test_demo_with_its_own_rsid_is_allowed(self, tmp_path):
        assert cli.main(["--demo", "--rsid", cli.DEMO_RSID, "--no-figures",
                         "--output", str(tmp_path / "out")]) == 0

    @pytest.mark.parametrize("bad", ["foo", "rs", "RS12;rm -rf /", "12345", "rs 12", "rsABC"])
    def test_a_value_that_is_not_an_rsid_is_refused(self, tmp_path, capsys, bad):
        """The rsID is interpolated into the Ensembl URL path, and every API
        query is built from whatever comes back."""
        assert cli.main(["--rsid", bad, "--output", str(tmp_path / "out")]) == 2
        assert "rsID" in capsys.readouterr().err

    @pytest.mark.parametrize("good", ["rs1", "rs3798220", "RS429358", "rs1800562"])
    def test_real_rsid_shapes_are_accepted(self, good):
        assert cli.validate_rsid(good) == good.lower()

    def test_an_unknown_skip_name_is_refused(self, tmp_path, capsys):
        """`--skip gtexx` was accepted, added to the skip set, and then reported
        in the Data Sources table as a source that had been skipped - so the
        user believed they had skipped GTEx while GTEx was queried."""
        assert cli.main(["--demo", "--skip", "gtexx", "--output", str(tmp_path / "out")]) == 2
        message = capsys.readouterr().err
        assert "gtexx" in message
        assert "gtex" in message

    def test_known_skip_names_and_aliases_are_accepted(self, tmp_path):
        assert cli.main(["--demo", "--skip", "gtex,bbj,ukb,ot,gwas", "--no-figures",
                         "--output", str(tmp_path / "out")]) == 0

    def test_input_replays_a_saved_bundle(self, tmp_path, monkeypatch):
        """AGENTS.md Code Style: every skill script accepts --input."""
        def explode(*args, **kwargs):
            raise AssertionError("--input must not touch the network")

        monkeypatch.setattr("gwas_lookup_api.base_client.BaseClient.get", explode)
        bundle = tmp_path / "saved.json"
        bundle.write_text(json.dumps(DEMO_DATA))
        out = tmp_path / "out"
        assert cli.main(["--input", str(bundle), "--no-figures", "--output", str(out)]) == 0
        assert cli.DEMO_RSID in (out / "report.md").read_text()

    def test_a_malformed_input_bundle_is_reported_not_raised(self, tmp_path, capsys):
        bad = tmp_path / "bad.json"
        bad.write_text("{not json")
        assert cli.main(["--input", str(bad), "--output", str(tmp_path / "out")]) == 2
        assert "JSON" in capsys.readouterr().err

    def test_no_arguments_is_reported_not_raised(self, tmp_path, capsys):
        assert cli.main(["--output", str(tmp_path / "out")]) == 2
        assert "--rsid" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Demo outputs and the output contract
# ---------------------------------------------------------------------------


class TestDemoOutputs:
    @pytest.fixture(scope="class")
    def out(self, tmp_path_factory):
        path = tmp_path_factory.mktemp("gl") / "out"
        assert cli.main(["--demo", "--output", str(path)]) == 0
        return path

    def test_every_promised_file_exists(self, out):
        for name in (
            "report.md",
            "result.json",
            "raw_results.json",
            "tables/gwas_associations.csv",
            "tables/phewas_ukb.csv",
            "tables/phewas_finngen.csv",
            "tables/phewas_bbj.csv",
            "tables/eqtl_associations.csv",
            "tables/credible_sets.csv",
            "reproducibility/commands.sh",
            "reproducibility/environment.yml",
            "reproducibility/api_versions.json",
            "reproducibility/checksums.sha256",
        ):
            assert (out / name).is_file(), name

    def test_report_carries_the_disclaimer(self, out):
        assert DISCLAIMER_FRAGMENT in (out / "report.md").read_text()

    def test_report_counts_match_the_demo_bundle(self, out):
        """The bundle holds the pre-fetched responses; the report's counts must
        be those responses' row counts, not a number from anywhere else."""
        payload = json.loads((out / "result.json").read_text())
        bundle = DEMO_DATA["api_results"]
        assert payload["summary"]["total_phewas_ukb"] == len(
            bundle["pheweb_ukb"].get("associations", [])
        )
        assert payload["summary"]["total_eqtls"] == len(bundle["gtex"].get("eqtls", []))

    def test_every_gwas_row_in_the_demo_is_genome_wide_significant(self, out):
        """Every association in the bundle has p <= 2e-8, which is below 5e-8."""
        import csv

        with (out / "tables" / "gwas_associations.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        assert rows
        for row in rows:
            assert float(row["pval"]) < GWS_THRESHOLD, row

    def test_result_json_version_matches_the_skill_md_frontmatter(self, out):
        import re

        import yaml

        text = (SKILL_DIR / "SKILL.md").read_text()
        front = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", text, re.S)[1])
        payload = json.loads((out / "result.json").read_text())
        assert payload["version"] == str(front["metadata"]["version"])

    def test_report_holds_no_absolute_output_path(self, out):
        assert str(out) not in (out / "report.md").read_text()

    def test_report_does_not_overstate_how_many_sources_it_queries(self, out):
        """The report's Methods section claimed "8 genomic databases in
        parallel". Six are dispatched in parallel; Ensembl resolves the variant
        first and PortalDev is a fallback."""
        text = (out / "report.md").read_text()
        assert "8 genomic databases in parallel" not in text
        assert "6" in text


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------


@settings(max_examples=300, deadline=None)
@given(exponent=st.integers(-300, -1), mantissa=st.floats(1.0, 9.5, allow_nan=False))
def test_mantissa_exponent_round_trips(mantissa, exponent):
    got = _compute_pval({"pvalue_mantissa": mantissa, "pvalue_exponent": exponent})
    assert got == pytest.approx(mantissa * 10.0 ** exponent, rel=1e-9)


@settings(max_examples=300, deadline=None)
@given(mlogp=st.floats(0, 300, allow_nan=False, width=32))
def test_minus_log10_round_trips(mlogp):
    got = _compute_pval({"mlogp": mlogp})
    assume(got is not None and got > 0)
    import math

    assert -math.log10(got) == pytest.approx(mlogp, abs=1e-6)


@settings(max_examples=300, deadline=None)
@given(pvals=st.lists(st.floats(0, 1, allow_nan=False, width=32), min_size=1, max_size=30))
def test_sorting_is_non_decreasing_in_pvalue(pvals):
    ordered = _sort_by_pval([{"pval": p} for p in pvals])
    seen = [item["pval"] for item in ordered]
    assert seen == sorted(seen)


@settings(max_examples=300, deadline=None)
@given(
    pval=st.floats(0, 1, allow_nan=False, width=32),
    smaller=st.floats(0, 1, allow_nan=False, width=32),
)
def test_a_smaller_pvalue_is_never_less_significant(pval, smaller):
    """More evidence in one direction never moves the result the other way."""
    assume(smaller <= pval)
    catalog = {
        "status": "ok",
        "associations": [{"trait": "t", "pval": pval}, {"trait": "t", "pval": smaller}],
    }
    rows = merge_gwas(catalog, {})
    by_p = {row["pval"]: row["genome_wide_significant"] for row in rows}
    if by_p.get(pval):
        assert by_p[smaller]


@settings(max_examples=100, deadline=None)
@given(
    statuses=st.lists(st.sampled_from(["ok", "error", "skipped"]), min_size=1, max_size=6)
)
def test_source_accounting_adds_up(statuses):
    api_results = {
        f"source_{i}": {"source": f"source_{i}", "status": status}
        for i, status in enumerate(statuses)
    }
    summary = merge_all(api_results)["summary"]
    assert summary["sources_ok"] == statuses.count("ok")
    assert summary["sources_failed"] == statuses.count("error")
    assert summary["any_source_ok"] == (statuses.count("ok") > 0)
