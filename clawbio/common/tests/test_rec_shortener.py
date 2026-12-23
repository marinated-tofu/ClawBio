"""Unit tests for clawbio.common.rec_shortener (structured table parser)."""

from hypothesis import example, given
from hypothesis import strategies as st

from clawbio.common.rec_shortener import (
    extract_all_recs_from_guidelines,
    extract_all_source_recs,
    extract_phenotype_rec,
    shorten_rec,
)


# ── extract_phenotype_rec ────────────────────────────────────────────────────

class TestExtractPhenotypeRec:
    """Test extracting recommendations from HTML guideline tables."""

    SAMPLE_TABLE = """
    <table>
    <tr><th>Phenotype</th><th>Implication</th><th>Therapeutic Recommendation</th><th>Classification of Recommendation</th></tr>
    <tr><td>CYP2D6 Ultrarapid Metabolizer</td><td>Increased formation of morphine</td><td>Avoid codeine. Use alternative analgesic.</td><td>Strong</td></tr>
    <tr><td>CYP2D6 Normal Metabolizer</td><td>Normal morphine formation</td><td>Use codeine label recommended dosing.</td><td>Strong</td></tr>
    <tr><td>CYP2D6 Intermediate Metabolizer</td><td>Reduced morphine formation</td><td>Use label recommended dosing. If no response, consider non-tramadol opioid.</td><td>Moderate</td></tr>
    <tr><td>CYP2D6 Poor Metabolizer</td><td>Greatly reduced morphine formation</td><td>Avoid codeine. Use alternative analgesic.</td><td>Strong</td></tr>
    </table>
    """

    def test_intermediate_metabolizer(self):
        rec, strength = extract_phenotype_rec(self.SAMPLE_TABLE, "Intermediate Metabolizer", "CYP2D6")
        assert "label recommended dosing" in rec
        assert strength == "Moderate"

    def test_poor_metabolizer(self):
        rec, strength = extract_phenotype_rec(self.SAMPLE_TABLE, "Poor Metabolizer", "CYP2D6")
        assert "Avoid codeine" in rec
        assert strength == "Strong"

    def test_normal_metabolizer(self):
        rec, strength = extract_phenotype_rec(self.SAMPLE_TABLE, "Normal Metabolizer", "CYP2D6")
        assert "label recommended dosing" in rec

    def test_no_match(self):
        rec, strength = extract_phenotype_rec(self.SAMPLE_TABLE, "Rapid Metabolizer", "CYP2D6")
        assert rec == ""
        assert strength == ""

    def test_empty_html(self):
        assert extract_phenotype_rec("", "Normal Metabolizer") == ("", "")

    def test_empty_phenotype(self):
        assert extract_phenotype_rec(self.SAMPLE_TABLE, "") == ("", "")

    def test_no_table(self):
        assert extract_phenotype_rec("<p>No tables here</p>", "Normal Metabolizer") == ("", "")


class TestExtractAllRecsFromGuidelines:
    """Test batch extraction from guideline list."""

    def test_cpic_prioritised(self):
        guidelines = [
            {
                "source": "DPWG",
                "name": "codeine guideline",
                "textMarkdown": {"html": """
                    <table>
                    <tr><th>Phenotype</th><th>Recommendation</th></tr>
                    <tr><td>IM</td><td>DPWG: monitor closely.</td></tr>
                    </table>
                """},
            },
            {
                "source": "CPIC",
                "name": "codeine guideline",
                "textMarkdown": {"html": """
                    <table>
                    <tr><th>Phenotype</th><th>Recommendation</th><th>Classification</th></tr>
                    <tr><td>Intermediate Metabolizer</td><td>Use label dosing.</td><td>Moderate</td></tr>
                    </table>
                """},
            },
        ]
        rec, strength, source = extract_all_recs_from_guidelines(
            guidelines, "codeine", "Intermediate Metabolizer", "CYP2D6"
        )
        assert rec == "Use label dosing."
        assert source == "CPIC"

    def test_no_match_returns_empty(self):
        rec, strength, source = extract_all_recs_from_guidelines(
            [], "codeine", "Intermediate Metabolizer"
        )
        assert rec == ""
        assert strength == ""
        assert source == ""

    def test_fallback_to_dpwg(self):
        guidelines = [
            {
                "source": "DPWG",
                "name": "codeine guideline",
                "textMarkdown": {"html": """
                    <table>
                    <tr><th>Phenotype</th><th>Recommendation</th></tr>
                    <tr><td>Intermediate Metabolizer</td><td>Monitor for reduced efficacy.</td></tr>
                    </table>
                """},
            },
        ]
        rec, strength, source = extract_all_recs_from_guidelines(
            guidelines, "codeine", "Intermediate Metabolizer"
        )
        assert rec == "Monitor for reduced efficacy."
        assert source == "DPWG"


# ── Phenotype matching edge cases ────────────────────────────────────────────

class TestPhenotypeMatching:
    """Test various phenotype string formats."""

    def test_vkorc1_sensitivity(self):
        html = """
        <table>
        <tr><th>VKORC1 Phenotype</th><th>Recommendation</th></tr>
        <tr><td>High Warfarin Sensitivity</td><td>Reduce warfarin dose significantly.</td></tr>
        <tr><td>Low Warfarin Sensitivity</td><td>Standard warfarin dosing.</td></tr>
        </table>
        """
        rec, _ = extract_phenotype_rec(html, "High Warfarin Sensitivity", "VKORC1")
        assert "Reduce" in rec

    def test_cyp3a5_expressor(self):
        html = """
        <table>
        <tr><th>Phenotype</th><th>Recommendation</th></tr>
        <tr><td>CYP3A5 Expressor</td><td>Increase starting dose.</td></tr>
        <tr><td>CYP3A5 Non-expressor</td><td>Use standard dose.</td></tr>
        </table>
        """
        rec, _ = extract_phenotype_rec(html, "CYP3A5 Non-expressor", "CYP3A5")
        assert "standard dose" in rec

    def test_slco1b1_function(self):
        html = """
        <table>
        <tr><th>Phenotype</th><th>Recommendation</th></tr>
        <tr><td>Normal Function</td><td>Standard statin dosing.</td></tr>
        <tr><td>Decreased Function</td><td>Lower starting dose.</td></tr>
        </table>
        """
        rec, _ = extract_phenotype_rec(html, "Normal Function", "SLCO1B1")
        assert "Standard" in rec


# ── Defect sweep: a recommendation must belong to the drug and the phenotype ──

_CLOPIDOGREL = {
    "source": "CPIC",
    "name": "Annotation of CPIC Guideline for clopidogrel and CYP2C19",
    "textMarkdown": {"html": """
        <table>
        <tr><th>Phenotype</th><th>Recommendation</th><th>Classification</th></tr>
        <tr><td>Poor Metabolizer</td><td>Avoid clopidogrel; use prasugrel.</td><td>Strong</td></tr>
        </table>
    """},
}


class TestGuidelineMustMatchTheDrug:
    """`gene` defaults to "", and `"" in name` is always True, so the drug
    filter fell open: every guideline in the list matched every drug."""

    def test_unrelated_drug_without_a_gene_gets_no_recommendation(self):
        assert extract_all_recs_from_guidelines(
            [_CLOPIDOGREL], "furosemide", "Poor Metabolizer"
        ) == ("", "", "")

    def test_unrelated_drug_without_a_gene_gets_no_source_recs(self):
        assert extract_all_source_recs(
            [_CLOPIDOGREL], "furosemide", "Poor Metabolizer"
        ) == []

    def test_empty_drug_name_matches_nothing(self):
        assert extract_all_recs_from_guidelines(
            [_CLOPIDOGREL], "", "Poor Metabolizer"
        ) == ("", "", "")

    def test_the_named_drug_still_matches_without_a_gene(self):
        rec, strength, source = extract_all_recs_from_guidelines(
            [_CLOPIDOGREL], "clopidogrel", "Poor Metabolizer"
        )
        assert rec == "Avoid clopidogrel; use prasugrel."
        assert (strength, source) == ("Strong", "CPIC")

    def test_the_gene_still_matches_when_one_is_given(self):
        rec, _, source = extract_all_recs_from_guidelines(
            [_CLOPIDOGREL], "some-other-drug", "Poor Metabolizer", gene="CYP2C19"
        )
        assert (rec, source) == ("Avoid clopidogrel; use prasugrel.", "CPIC")


_CYP3A5_TABLE = """
    <table>
    <tr><th>Phenotype</th><th>Recommendation</th><th>Classification</th></tr>
    <tr><td>CYP3A5 Non-expressor</td><td>Standard starting dose of tacrolimus.</td><td>Strong</td></tr>
    </table>
"""


class TestNegatedPhenotypeIsNotTheSamePhenotype:
    """`\\bexpressor\\b` matches inside `non-expressor` because the hyphen is a
    word boundary, so an expressor was handed the non-expressor's row."""

    def test_expressor_does_not_match_a_non_expressor_row(self):
        assert extract_phenotype_rec(_CYP3A5_TABLE, "CYP3A5 Expressor", "CYP3A5") == ("", "")

    def test_bare_expressor_does_not_match_a_non_expressor_row(self):
        assert extract_phenotype_rec(_CYP3A5_TABLE, "Expressor", "CYP3A5") == ("", "")

    def test_non_expressor_still_matches_its_own_row(self):
        rec, strength = extract_phenotype_rec(_CYP3A5_TABLE, "CYP3A5 Non-expressor", "CYP3A5")
        assert rec == "Standard starting dose of tacrolimus."
        assert strength == "Strong"

    def test_expressor_matches_its_own_row(self):
        table = _CYP3A5_TABLE.replace("CYP3A5 Non-expressor", "CYP3A5 Expressor")
        rec, _ = extract_phenotype_rec(table, "CYP3A5 Expressor", "CYP3A5")
        assert rec == "Standard starting dose of tacrolimus."


class TestShortenRec:
    @given(st.text(max_size=400))
    @example("")
    @example("Use label recommended dosing.g Utilize an alternative analgesic.")
    def test_never_longer_than_the_cap(self, text):
        assert len(shorten_rec(text)) <= 120
