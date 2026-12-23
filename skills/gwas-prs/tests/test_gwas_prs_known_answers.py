"""Known-answer tests for gwas-prs.

Every expected value here comes from outside the implementation: a standard
normal table, hand arithmetic on the additive PRS model, the textbook
Hardy-Weinberg expressions for the mean and variance of an additive score, or
the bundled panel files read as data. Each docstring names its source.
"""
from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests
from hypothesis import given, settings
from hypothesis import strategies as st

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

import gwas_prs  # noqa: E402


# --------------------------------------------------------------------------- #
# Normal CDF: values read off a standard normal table
# --------------------------------------------------------------------------- #


class TestPercentileFromZ:
    """_percentile_from_z must be the standard normal CDF, in percent."""

    @pytest.mark.parametrize(
        "z, expected",
        [
            (0.0, 50.0),
            (1.0, 84.134),
            (-1.0, 15.866),
            (1.96, 97.5),
            (-1.96, 2.5),
            (1.645, 95.0),
            (-2.576, 0.5),
            (2.0, 97.725),
        ],
    )
    def test_matches_standard_normal_table(self, z, expected):
        """Source: standard normal distribution table.

        Phi(0)=0.5000, Phi(1)=0.84134, Phi(1.96)=0.97500, Phi(1.645)=0.95000,
        Phi(2)=0.97725, Phi(-2.576)=0.00500 (Abramowitz & Stegun Table 26.1;
        the same values any introductory statistics z-table prints).
        """
        assert gwas_prs._percentile_from_z(z) == pytest.approx(expected, abs=0.02)

    def test_symmetric_about_fifty(self):
        """Phi(-z) = 1 - Phi(z) for the standard normal, so the two
        percentiles must sum to 100."""
        for z in (0.3, 1.1, 2.4, 3.3):
            total = gwas_prs._percentile_from_z(z) + gwas_prs._percentile_from_z(-z)
            assert total == pytest.approx(100.0, abs=1e-9)

    @given(z=st.floats(min_value=-8.0, max_value=8.0, allow_nan=False))
    @settings(max_examples=200, deadline=None)
    def test_is_a_cdf(self, z):
        """A CDF is bounded to [0, 100] here and never decreases."""
        pct = gwas_prs._percentile_from_z(z)
        assert 0.0 <= pct <= 100.0
        assert gwas_prs._percentile_from_z(z + 0.25) >= pct


# --------------------------------------------------------------------------- #
# Risk bands
# --------------------------------------------------------------------------- #


class TestRiskCategories:
    """The bands documented in SKILL.md, including which side a cutoff is on."""

    @pytest.mark.parametrize(
        "percentile, label",
        [
            (0.0, "Low"),
            (12.5, "Low"),
            (25.0, "Low"),
            (25.1, "Average"),
            (50.0, "Average"),
            (75.0, "Average"),
            (75.1, "Elevated"),
            (90.0, "Elevated"),
            (95.0, "Elevated"),
            (95.1, "High"),
            (100.0, "High"),
        ],
    )
    def test_bands_and_their_edges(self, percentile, label):
        """Source: skills/gwas-prs/SKILL.md "Assign risk category", which
        documents Low <= 25, Average <= 75, Elevated <= 95, High above 95,
        with a percentile exactly on a cutoff falling in the lower band.
        """
        assert gwas_prs._assign_risk_category(percentile) == label

    def test_thresholds_are_the_documented_numbers(self):
        """SKILL.md names 25 / 75 / 95 as the cutoffs; a change to the table
        without a change to the documentation is the bug this pins."""
        assert [t for t, _ in gwas_prs.RISK_CATEGORIES] == [25, 75, 95, 100]


# --------------------------------------------------------------------------- #
# Allele dosage
# --------------------------------------------------------------------------- #


class TestAlleleDosage:
    """Dosage is the count of effect-allele copies in the called genotype."""

    @pytest.mark.parametrize(
        "genotype, effect, expected",
        [
            ("AA", "A", 2),
            ("AG", "A", 1),
            ("GA", "A", 1),
            ("GG", "A", 0),
            ("aa", "A", 2),  # lower case call
            ("AG", "a", 1),  # lower case effect allele
            ("A", "A", 1),  # hemizygous (male X)
            ("G", "A", 0),
        ],
    )
    def test_counts_copies(self, genotype, effect, expected):
        """Source: the additive genetic model used by every PRS method --
        dosage in {0, 1, 2} is the number of effect alleles carried
        (Choi, Mak & O'Reilly 2020, Nature Protocols 15:2759, "Tutorial: a
        guide to performing polygenic risk score analyses", eq. for PRS_j).
        """
        assert gwas_prs.compute_allele_dosage(genotype, effect) == expected

    @given(
        a1=st.sampled_from("ACGT"),
        a2=st.sampled_from("ACGT"),
        effect=st.sampled_from("ACGT"),
    )
    @settings(max_examples=200, deadline=None)
    def test_dosage_never_leaves_zero_to_two(self, a1, a2, effect):
        """For any diploid call of two bases the dosage is 0, 1 or 2, and it
        equals the number of matching characters."""
        dosage = gwas_prs.compute_allele_dosage(a1 + a2, effect)
        assert dosage in (0, 1, 2)
        assert dosage == (a1 == effect) + (a2 == effect)


# --------------------------------------------------------------------------- #
# The additive score, by hand
# --------------------------------------------------------------------------- #


def _write_scoring_file(path: Path, rows: list[tuple[str, str, str, float, float | None]]) -> Path:
    """Write a minimal PGS-Catalog-shaped scoring file.

    rows: (rsid, effect_allele, other_allele, weight, allele_freq or None)
    """
    header = ["rsID", "effect_allele", "other_allele", "effect_weight"]
    with_freq = any(row[4] is not None for row in rows)
    if with_freq:
        header.append("allelefrequency_effect")
    lines = [
        "#pgs_id=PGSTEST01",
        "#genome_build=GRCh37",
        "\t".join(header),
    ]
    for rsid, effect, other, weight, freq in rows:
        fields = [rsid, effect, other, f"{weight}"]
        if with_freq:
            fields.append("" if freq is None else f"{freq}")
        lines.append("\t".join(fields))
    path.write_text("\n".join(lines) + "\n")
    return path


class TestAdditiveScore:
    """PRS = sum over variants of weight * dosage (Choi 2020, as above)."""

    def test_hand_computed_score(self, tmp_path):
        """Hand arithmetic.

        rs1 w=0.50 effect A, call AA -> dosage 2 -> 1.00
        rs2 w=0.20 effect C, call CT -> dosage 1 -> 0.20
        rs3 w=1.00 effect G, call TT -> dosage 0 -> 0.00
        rs4 w=-0.40 effect T, call TT -> dosage 2 -> -0.80
        Sum = 1.00 + 0.20 + 0.00 - 0.80 = 0.40 over 4 of 4 variants.
        """
        scoring = _write_scoring_file(
            tmp_path / "s.txt",
            [
                ("rs1", "A", "G", 0.50, None),
                ("rs2", "C", "T", 0.20, None),
                ("rs3", "G", "T", 1.00, None),
                ("rs4", "T", "C", -0.40, None),
            ],
        )
        variants = gwas_prs.parse_scoring_file(scoring)
        prs = gwas_prs.calculate_prs(
            {"rs1": "AA", "rs2": "CT", "rs3": "TT", "rs4": "TT"}, variants
        )
        assert prs["raw_score"] == pytest.approx(0.40)
        assert prs["variants_used"] == 4
        assert prs["variants_missing"] == 0
        assert prs["overlap_fraction"] == pytest.approx(1.0)

    def test_missing_variants_are_counted_not_imputed(self, tmp_path):
        """A variant absent from the genotype file contributes 0.0 and is
        reported as missing; the additive model has no mean-imputation here,
        so the overlap fraction is what tells a reader the score is partial.

        rs1 (AA, w=0.5) scores 1.00; rs2 and rs3 are absent -> raw 1.00,
        2 missing, overlap 1/3.
        """
        scoring = _write_scoring_file(
            tmp_path / "s.txt",
            [
                ("rs1", "A", "G", 0.50, None),
                ("rs2", "C", "T", 0.20, None),
                ("rs3", "G", "T", 1.00, None),
            ],
        )
        variants = gwas_prs.parse_scoring_file(scoring)
        prs = gwas_prs.calculate_prs({"rs1": "AA"}, variants)
        assert prs["raw_score"] == pytest.approx(1.00)
        assert prs["variants_used"] == 1
        assert prs["variants_missing"] == 2
        assert prs["overlap_fraction"] == pytest.approx(1 / 3)
        statuses = {v["rsid"]: v["status"] for v in prs["per_variant"]}
        assert statuses == {"rs1": "scored", "rs2": "missing", "rs3": "missing"}

    def test_empty_scoring_file_scores_nothing(self, tmp_path):
        """No variants means no score and an overlap of 0.0, not a division
        by zero."""
        scoring = _write_scoring_file(tmp_path / "s.txt", [])
        variants = gwas_prs.parse_scoring_file(scoring)
        assert variants == []
        prs = gwas_prs.calculate_prs({"rs1": "AA"}, variants)
        assert prs["raw_score"] == 0.0
        assert prs["variants_total"] == 0
        assert prs["overlap_fraction"] == 0.0

    @given(
        weights=st.lists(
            st.floats(min_value=-2.0, max_value=2.0, allow_nan=False),
            min_size=1,
            max_size=8,
        )
    )
    @settings(max_examples=100, deadline=None)
    def test_homozygous_effect_calls_give_twice_the_weight_sum(self, weights):
        """Property: with every call homozygous for the effect allele every
        dosage is 2, so PRS = 2 * sum(weights) exactly (additive model)."""
        rows = [
            (f"rs{i}", "A", "G", w, None) for i, w in enumerate(weights)
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            scoring = _write_scoring_file(Path(tmpdir) / "s.txt", rows)
            variants = gwas_prs.parse_scoring_file(scoring)
        genotypes = {f"rs{i}": "AA" for i in range(len(weights))}
        prs = gwas_prs.calculate_prs(genotypes, variants)
        assert prs["raw_score"] == pytest.approx(2.0 * sum(weights), abs=1e-9)
        assert prs["overlap_fraction"] == pytest.approx(1.0)


# --------------------------------------------------------------------------- #
# Percentile estimation
# --------------------------------------------------------------------------- #


class TestPercentileEstimation:
    """Tier 1 (curated mean/SD) and tier 2 (Hardy-Weinberg null)."""

    def test_curated_reference_z_and_percentile(self):
        """Hand arithmetic against the panel's own reference distribution.

        CLAWBIO-T2D-8 is stored with mean 1.12 and sd 0.30 (CURATED_SCORES and
        the generated curated_scores.json). A raw score of 1.42 is therefore
        exactly one SD above the mean: z = (1.42 - 1.12) / 0.30 = 1.0, and
        Phi(1) = 0.84134 -> 84.1st percentile, which is the "Elevated" band
        (above 75, at or below 95).
        """
        out = gwas_prs.estimate_percentile(1.42, "CLAWBIO-T2D-8", [])
        assert out["method"] == "curated_reference"
        assert out["z_score"] == pytest.approx(1.0, abs=1e-6)
        assert out["percentile"] == pytest.approx(84.1, abs=0.05)
        assert out["risk_category"] == "Elevated"
        assert out["reference_population"] == "EUR"

    def test_curated_reference_at_the_mean_is_the_median(self):
        """A raw score equal to the stored mean is z = 0, the 50th
        percentile, and "Average" risk."""
        out = gwas_prs.estimate_percentile(1.12, "CLAWBIO-T2D-8", [])
        assert out["z_score"] == pytest.approx(0.0, abs=1e-9)
        assert out["percentile"] == pytest.approx(50.0, abs=0.05)
        assert out["risk_category"] == "Average"

    def test_allele_frequency_null_matches_hardy_weinberg_by_hand(self):
        """Source: Hardy-Weinberg expectations for an additive score.

        Under HWE the dosage of variant i has mean 2p_i and variance
        2 p_i (1 - p_i), so for PRS = sum(w_i * dosage_i) with independent
        loci: E[PRS] = sum(2 p_i w_i) and Var[PRS] = sum(2 p_i (1-p_i) w_i^2)
        (Falconer & Mackay, Introduction to Quantitative Genetics, 4th ed.,
        ch. 7-8).

        With three variants of p = 0.5 and w = 1.0:
          E = 3 * 2 * 0.5 * 1 = 3.0
          Var = 3 * 2 * 0.5 * 0.5 * 1 = 1.5, SD = sqrt(1.5) = 1.224745
        A raw score of 3.0 is therefore z = 0 -> 50th percentile, and a raw
        score of 4.224745 is z = 1.0 -> 84.1st percentile.
        """
        variants = [
            {"rsid": f"rs{i}", "effect_allele": "A", "effect_weight": 1.0,
             "allele_freq": 0.5}
            for i in range(3)
        ]
        at_mean = gwas_prs.estimate_percentile(3.0, "PGSTEST01", variants)
        assert at_mean["method"] == "allele_frequency_estimate"
        assert at_mean["z_score"] == pytest.approx(0.0, abs=1e-6)
        assert at_mean["percentile"] == pytest.approx(50.0, abs=0.05)

        one_sd = gwas_prs.estimate_percentile(
            3.0 + math.sqrt(1.5), "PGSTEST01", variants
        )
        assert one_sd["z_score"] == pytest.approx(1.0, abs=1e-3)
        assert one_sd["percentile"] == pytest.approx(84.1, abs=0.05)

    def test_no_frequencies_means_no_percentile(self):
        """With fewer than three usable frequencies and no curated
        distribution there is no honest null, so no percentile and no risk
        category may be reported."""
        variants = [
            {"rsid": "rs1", "effect_allele": "A", "effect_weight": 1.0},
            {"rsid": "rs2", "effect_allele": "A", "effect_weight": 1.0},
        ]
        out = gwas_prs.estimate_percentile(2.0, "PGSTEST01", variants)
        assert out["method"] == "unavailable"
        assert out["percentile"] is None
        assert out["risk_category"] is None

    def test_degenerate_frequencies_are_not_used(self):
        """Frequencies of 0 or 1 carry no variance, so they cannot form a
        null distribution; with only those the method stays unavailable
        rather than dividing by a zero SD."""
        variants = [
            {"rsid": f"rs{i}", "effect_allele": "A", "effect_weight": 1.0,
             "allele_freq": freq}
            for i, freq in enumerate((0.0, 1.0, 0.0, 1.0))
        ]
        out = gwas_prs.estimate_percentile(2.0, "PGSTEST01", variants)
        assert out["method"] == "unavailable"
        assert out["percentile"] is None


# --------------------------------------------------------------------------- #
# Bundled panels as data
# --------------------------------------------------------------------------- #


class TestBundledPanels:
    """The demo panels are data files; these read them, not the code."""

    def test_t2d_panel_rows(self):
        """Source: skills/gwas-prs/data/CLAWBIO-T2D-8_GRCh37.txt read as a
        table. The panel is eight established type 2 diabetes loci; rs7903146
        (TCF7L2) carries the largest weight, as it does in every published
        T2D score."""
        variants = gwas_prs.parse_scoring_file(
            gwas_prs.curated_panel_path("CLAWBIO-T2D-8")
        )
        assert len(variants) == 8
        by_rsid = {v["rsid"]: v for v in variants}
        assert "rs7903146" in by_rsid
        tcf7l2 = by_rsid["rs7903146"]
        assert tcf7l2["effect_allele"] == "T"
        assert tcf7l2["effect_weight"] == max(
            v["effect_weight"] for v in variants
        )

    def test_every_curated_panel_file_is_marked_as_a_demo_panel(self):
        """A curated panel must never be mistaken for a PGS Catalog score:
        each bundled file carries the CURATED_PANEL_MARKER comment, which is
        what is_curated_demo_panel looks for (issue #356)."""
        for panel_id in gwas_prs.CURATED_SCORES:
            path = gwas_prs.curated_panel_path(panel_id)
            assert path.exists(), path
            assert gwas_prs.is_curated_demo_panel(path) is True

    def test_unknown_panel_id_is_refused(self):
        """An id that is not a curated panel raises rather than guessing a
        path that does not exist."""
        with pytest.raises(KeyError):
            gwas_prs.curated_panel_path("CLAWBIO-NOT-A-PANEL")

    def test_a_real_catalog_accession_is_not_a_demo_panel(self, tmp_path):
        """A file without the marker is not a curated panel, however much it
        looks like one."""
        path = _write_scoring_file(
            tmp_path / "PGS000013_hmPOS_GRCh37.txt",
            [("rs7903146", "T", "C", 0.31, 0.28)],
        )
        assert gwas_prs.is_curated_demo_panel(path) is False
        assert gwas_prs.is_curated_demo_panel(tmp_path / "absent.txt") is False


# --------------------------------------------------------------------------- #
# The PGS Catalog being unreachable
# --------------------------------------------------------------------------- #


class TestCatalogUnreachable:
    """With the catalog unreachable the skill must say so and invent nothing.

    requests raises ConnectionError, ProxyError, Timeout and HTTPError, all of
    them subclasses of requests.RequestException and only the last a subclass
    of HTTPError (requests documentation, "Errors and Exceptions"). A handler
    that names HTTPError alone therefore lets a network failure escape as a
    traceback.
    """

    @pytest.mark.parametrize(
        "exc",
        [
            requests.ConnectionError("proxy refused"),
            requests.exceptions.ProxyError("tunnel refused"),
            requests.Timeout("timed out"),
            requests.HTTPError("503 Server Error"),
        ],
    )
    def test_trait_search_failure_is_reported_not_raised(
        self, exc, tmp_path, capsys, monkeypatch
    ):
        """Every transport failure must end in a message and a non-zero exit,
        never an unhandled requests exception."""
        genotype = tmp_path / "g.txt"
        genotype.write_text(
            "# rsid\tchromosome\tposition\tgenotype\n"
            "rs7903146\t10\t114758349\tCT\n"
        )
        argv = [
            "gwas_prs.py",
            "--input", str(genotype),
            "--trait", "type 2 diabetes",
            "--output", str(tmp_path / "out"),
        ]
        monkeypatch.setattr(sys, "argv", argv)
        client = MagicMock()
        client.search_traits.side_effect = exc
        with patch.object(gwas_prs, "PGSCatalogClient", return_value=client):
            with pytest.raises(SystemExit) as excinfo:
                gwas_prs.main()
        assert excinfo.value.code == 1
        out = capsys.readouterr().out
        assert "Error searching traits" in out

    @pytest.mark.parametrize(
        "exc",
        [
            requests.ConnectionError("proxy refused"),
            requests.exceptions.ProxyError("tunnel refused"),
            requests.Timeout("timed out"),
            requests.HTTPError("404 Not Found"),
        ],
    )
    def test_scoring_file_download_failure_is_reported_not_raised(
        self, exc, tmp_path, capsys, monkeypatch
    ):
        """A failed download of a named accession must exit with a message
        rather than a traceback, and must not produce a report."""
        genotype = tmp_path / "g.txt"
        genotype.write_text(
            "# rsid\tchromosome\tposition\tgenotype\n"
            "rs7903146\t10\t114758349\tCT\n"
        )
        outdir = tmp_path / "out"
        argv = [
            "gwas_prs.py",
            "--input", str(genotype),
            "--pgs-id", "PGS000013",
            "--output", str(outdir),
        ]
        monkeypatch.setattr(sys, "argv", argv)
        client = MagicMock()
        client.get_score_metadata.return_value = {
            "trait_efo": [{"label": "coronary artery disease"}],
            "variants_number": 100,
        }
        client.download_scoring_file.side_effect = exc
        with patch.object(gwas_prs, "PGSCatalogClient", return_value=client):
            with pytest.raises(SystemExit) as excinfo:
                gwas_prs.main()
        assert excinfo.value.code == 1
        out = capsys.readouterr().out
        assert "Error downloading scoring file" in out
        assert not (outdir / "prs_report.md").exists()


# --------------------------------------------------------------------------- #
# The disclaimer SKILL.md requires
# --------------------------------------------------------------------------- #


class TestDisclaimer:
    """SKILL.md's Safety section fixes the wording every report must carry."""

    REQUIRED = (
        "Polygenic risk scores reflect statistical associations from "
        "population studies and do not determine individual outcomes."
    )

    def test_prs_disclaimer_contains_both_required_sentences(self):
        """Source: skills/gwas-prs/SKILL.md, Safety -> "Always include this
        disclaimer in every report". It requires the shared ClawBio sentence
        and the PRS-specific sentence; the shared disclaimer alone does not
        satisfy it."""
        assert "ClawBio is a research and educational tool" in gwas_prs.PRS_DISCLAIMER
        assert "not a medical device" in gwas_prs.PRS_DISCLAIMER
        assert self.REQUIRED in gwas_prs.PRS_DISCLAIMER

    def test_demo_report_carries_the_disclaimer(self, tmp_path, monkeypatch):
        """The offline demo writes a real report; the required wording must be
        in it, not only in a constant."""
        outdir = tmp_path / "demo"
        monkeypatch.setattr(
            sys, "argv", ["gwas_prs.py", "--demo", "--output", str(outdir)]
        )
        gwas_prs.main()
        report = (outdir / "prs_report.md").read_text()
        assert self.REQUIRED in report
