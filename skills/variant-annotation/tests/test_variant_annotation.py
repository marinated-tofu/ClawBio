"""Tests for the variant-annotation skill."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, cast

import pytest
import requests
from hypothesis import example, given
from hypothesis import strategies as st

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_SKILL_DIR = Path(__file__).resolve().parent.parent

if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
if str(_SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(_SKILL_DIR))

import variant_annotation as va

needs_pysam = pytest.mark.skipif(importlib.util.find_spec("pysam") is None, reason="needs pysam (uv sync --extra region-fetch)")


DEMO_VCF = _SKILL_DIR / "example_data" / "synthetic_clinvar_panel.vcf"


@pytest.fixture
def parsed_demo_records() -> list[dict]:
    return va.parse_vcf(DEMO_VCF)


@pytest.fixture
def record_template() -> dict:
    return {
        "input_id": "rsTest",
        "chrom": "1",
        "pos": 100,
        "ref": "G",
        "alt": "A",
        "genotype": "G/A",
    }


@pytest.fixture
def vep_entry() -> dict:
    return {
        "id": "rsTest",
        "input": "1 100 100 G/A +",
        "variant_class": "SNV",
        "most_severe_consequence": "missense_variant",
        "warnings": ["pick_order_warning"],
        "transcript_consequences": [
            {
                "transcript_id": "ENST000001",
                "gene_symbol": "GENE1",
                "gene_id": "ENSG000001",
                "consequence_terms": ["synonymous_variant"],
                "impact": "LOW",
                "canonical": 1,
                "hgvsc": "ENST000001:c.100G>A",
                "hgvsp": "ENSP000001:p.Gly34Ser",
            },
            {
                "transcript_id": "ENST000002",
                "gene_symbol": "GENE1",
                "gene_id": "ENSG000001",
                "consequence_terms": ["stop_gained", "missense_variant"],
                "impact": "HIGH",
                "mane_select": "NM_000001.1",
                "hgvsc": "ENST000002:c.100G>A",
                "hgvsp": "ENSP000002:p.Trp34Ter",
            },
        ],
        "colocated_variants": [
            {
                "id": "rsTest",
                "clin_sig": ["pathogenic", "likely_pathogenic"],
                "clinvar_accession": "VCV000000001",
                "frequencies": {
                    "A": {
                        "gnomad": 0.0005,
                        "gnomad_afr": 0.0008,
                        "1000GENOMES:phase_3:ALL": 0.004,
                    }
                },
                "gnomad_af": 0.0005,
                "afr_af": 0.02,
            }
        ],
    }


class DummyResponse:
    def __init__(
        self, payload: list[dict], status_code: int = 200, headers: dict | None = None
    ):
        self._payload = payload
        self.status_code = status_code
        self.headers = headers or {}

    def json(self) -> list[dict]:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")


class DummySession:
    def __init__(self, responses: list[DummyResponse]):
        self.responses = list(responses)
        self.headers: dict[str, str] = {}
        self.calls: list[dict] = []

    def post(
        self,
        url: str,
        params: dict | None = None,
        json: dict | None = None,
        timeout: int | None = None,
    ):
        self.calls.append(
            {"url": url, "params": params, "json": json, "timeout": timeout}
        )
        return self.responses.pop(0)


@needs_pysam
def test_parse_vcf_reads_demo_variants(parsed_demo_records):
    assert len(parsed_demo_records) == 20

    ids = {record["input_id"] for record in parsed_demo_records}
    assert {"rs1801133", "rs1799853", "rs1057910", "rs9923231"}.issubset(ids)

    vkorc1 = next(
        record for record in parsed_demo_records if record["input_id"] == "rs9923231"
    )
    apoe = next(
        record for record in parsed_demo_records if record["input_id"] == "rs7412"
    )
    assert vkorc1["genotype"] == "A/A"
    assert apoe["genotype"] == "C/C"


def test_parse_vcf_raises_without_pysam(monkeypatch):
    monkeypatch.setattr(va, "pysam", None)
    with pytest.raises(ImportError, match="pysam"):
        va.parse_vcf(DEMO_VCF)


@needs_pysam
def test_batch_variants_and_region_string(parsed_demo_records):
    batches = va.batch_variants(parsed_demo_records, batch_size=7)
    assert [len(batch) for batch in batches] == [7, 7, 6]

    vep_string = va.build_vep_variant_string(parsed_demo_records[0])
    assert vep_string == "1 11794419 11794419 T/A +"


def test_annotation_helpers_prioritize_severity_and_extract_fields(
    record_template, vep_entry
):
    best = va.choose_best_annotation(vep_entry)
    assert best["consequence"] == "stop_gained"
    assert best["impact"] == "HIGH"
    assert best["feature_id"] == "ENST000002"

    clinvar = va.extract_clinvar_fields(vep_entry)
    assert clinvar["clinvar_significance"] == "pathogenic;likely_pathogenic"
    assert clinvar["clinvar_accessions"] == "VCV000000001;rsTest"

    freqs = va.extract_frequency_fields(vep_entry, "A")
    assert freqs["gnomad_af"] == pytest.approx(0.0005)
    assert freqs["global_af"] == pytest.approx(0.0005)
    assert freqs["max_af"] == pytest.approx(0.02)
    assert freqs["highest_frequency_population"] == "afr_af"
    assert freqs["population_outlier_flag"] is False

    annotation = va.normalize_annotation(record_template, vep_entry)
    assert annotation["gene"] == "GENE1"
    assert annotation["impact_tier"] == "HIGH"
    assert annotation["clinvar_bucket"] == "pathogenic_or_likely_pathogenic"
    assert annotation["is_rare"] is True
    assert annotation["clinically_relevant"] is True
    assert annotation["priority_bucket"] == "Tier 1"
    assert annotation["priority_score"] > 0
    assert annotation["warning"] == "pick_order_warning"


def test_pathogenic_and_list_helpers():
    assert va.ensure_list(None) == []
    assert va.ensure_list(("a", "b")) == ["a", "b"]
    assert va.join_unique(["x", "x", "y", ""]) == "x;y"
    assert va.to_float("0.5") == pytest.approx(0.5)
    assert va.to_float(".") is None
    assert va.has_pathogenic_clinvar("benign/pathogenic") is True
    assert va.has_pathogenic_clinvar("drug_response") is False
    assert va.classify_clinvar_bucket("drug_response") == "drug_response"
    assert va.classify_clinvar_bucket("Conflicting classifications") == "conflicting"
    assert va.impact_tier("HIGH") == "HIGH"
    assert va.impact_tier("") == "UNKNOWN"
    assert (
        va.is_clinically_relevant(
            {"gnomad_af": 0.01, "clinvar_significance": "pathogenic"}
        )
        is False
    )


def test_choose_best_annotation_falls_back_to_top_level():
    entry = {"most_severe_consequence": "intergenic_variant", "impact": "MODIFIER"}
    best = va.choose_best_annotation(entry)
    assert best["consequence"] == "intergenic_variant"
    assert best["impact"] == "MODIFIER"
    assert best["gene"] == ""


def test_annotate_variants_success_missing_and_error(record_template, vep_entry):
    records = [
        record_template,
        {**record_template, "input_id": "rsMissing", "pos": 101},
        {**record_template, "input_id": "rsError", "pos": 102},
    ]

    class FakeClient:
        def __init__(self):
            self.calls = 0

        def annotate_batch(self, variant_strings, assembly="GRCh38"):
            self.calls += 1
            if self.calls == 1:
                return [vep_entry]
            raise RuntimeError("backend unavailable")

    annotations, failures, metadata = va.annotate_variants(
        records,
        cast(Any, FakeClient()),
        batch_size=2,
    )
    assert len(annotations) == 3
    assert len(failures) == 2
    assert metadata["batches_sent"] == 2
    assert metadata["failed_batches"] == 1

    statuses = {row["input_id"]: row["vep_status"] for row in annotations}
    assert statuses["rsTest"] == "ok"
    assert statuses["rsMissing"] == "missing"
    assert statuses["rsError"] == "error"


def test_vep_client_caches_and_retries(tmp_path, monkeypatch):
    responses = [
        DummyResponse([], status_code=429, headers={"Retry-After": "0"}),
        DummyResponse([{"id": "rs1"}], status_code=200),
    ]
    session = DummySession(responses)
    client = va.VEPClient(cache_dir=tmp_path, use_cache=True, rate_interval=0)
    client.session = session  # type: ignore[assignment]

    sleep_calls = []
    monkeypatch.setattr(va.time, "sleep", lambda seconds: sleep_calls.append(seconds))

    first = client.annotate_batch(["1 100 100 G/A +"])
    second = client.annotate_batch(["1 100 100 G/A +"])

    assert first == [{"id": "rs1"}]
    assert second == first
    assert len(session.calls) == 2
    assert sleep_calls == [0.0]
    assert any(tmp_path.iterdir())


def test_write_outputs_and_report_generation(tmp_path, record_template, vep_entry):
    annotation = va.normalize_annotation(record_template, vep_entry)
    tsv_path = va.write_tsv(tmp_path, [annotation])
    report = va.generate_markdown_report(
        input_path=DEMO_VCF,
        output_dir=tmp_path,
        annotations=[annotation],
        failures=[],
        metadata={
            "assembly": "GRCh38",
            "batch_size": 200,
            "batches_sent": 1,
            "failed_batches": 0,
        },
        tsv_path=tsv_path,
    )

    assert tsv_path.exists()
    with tsv_path.open() as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        rows = list(reader)
    assert reader.fieldnames == va.ANNOTATED_COLUMNS
    assert len(rows) == 1
    assert rows[0]["input_id"] == "rsTest"
    assert rows[0]["gene"] == "GENE1"
    assert rows[0]["priority_bucket"] == "Tier 1"
    assert rows[0]["clinvar_bucket"] == "pathogenic_or_likely_pathogenic"
    assert rows[0]["clinically_relevant"] == "true"
    assert "Variant Annotation Report" in report
    assert "Top Prioritized Variants" in report
    assert "Clinically Relevant Findings" in report
    assert "Impact Tiers" in report
    assert "research and educational tool" in report


def test_reproducibility_commands_are_portable(tmp_path):
    """commands.sh replays from any clone: no bare script name, no machine paths."""
    out = tmp_path / "out"
    args = argparse.Namespace(
        demo=True,
        assembly="GRCh38",
        batch_size=200,
        no_cache=False,
        cache_dir=va.DEFAULT_CACHE_DIR,
    )
    text = va.write_reproducibility_bundle(out, args, va.DEFAULT_DEMO_INPUT).read_text()
    assert '"$CLAWBIO_ROOT/skills/variant-annotation/variant_annotation.py"' in text
    assert "--demo" in text and '"$OUTPUT_DIR"' in text
    assert str(out) not in text
    assert str(Path.home()) not in text  # the default cache dir is not recorded
    assert (out / "reproducibility" / "environment.yml").is_file()
    assert (out / "commands.sh").read_text() == text


def test_write_reproducibility_bundle(tmp_path):
    args = argparse.Namespace(
        demo=False,
        assembly="GRCh38",
        batch_size=123,
        no_cache=False,
        cache_dir=str(tmp_path / "cache"),
    )
    commands_path = va.write_reproducibility_bundle(tmp_path, args, DEMO_VCF)
    flat = " ".join(commands_path.read_text().replace("\\\n", " ").split())
    assert "--input" in flat
    assert '"$CLAWBIO_ROOT/skills/variant-annotation/example_data/' in flat
    assert "--batch-size 123" in flat
    assert f'--cache-dir "{(tmp_path / "cache").resolve()}"' in flat  # a custom cache is kept


@needs_pysam
def test_run_pipeline_writes_expected_files(tmp_path, monkeypatch):
    flagged_ids = {"rs1801133", "rs6025", "rs334"}

    def make_annotation(record: dict) -> dict:
        is_flagged = record["input_id"] in flagged_ids
        clinvar_bucket = (
            "pathogenic_or_likely_pathogenic" if is_flagged else "drug_response"
        )
        reasons = "rare_pathogenic_clinvar" if is_flagged else "drug_response"
        return {
            "input_id": record["input_id"],
            "chrom": record["chrom"],
            "pos": record["pos"],
            "ref": record["ref"],
            "alt": record["alt"],
            "genotype": record["genotype"],
            "gene": f"GENE_{record['input_id']}",
            "gene_id": f"ENSG_{record['input_id']}",
            "feature_type": "transcript",
            "feature_id": f"ENST_{record['input_id']}",
            "consequence": "missense_variant",
            "all_consequences": "missense_variant;synonymous_variant",
            "impact": "MODERATE",
            "impact_tier": "MODERATE",
            "consequence_severity_rank": 12,
            "hgvsc": f"c.{record['pos']}{record['ref']}>{record['alt']}",
            "hgvsp": "p.MockVariant",
            "clinvar_significance": "pathogenic" if is_flagged else "drug_response",
            "clinvar_bucket": clinvar_bucket,
            "clinvar_accessions": f"VCV_{record['input_id']};{record['input_id']}",
            "is_rare": is_flagged,
            "gnomad_af": 0.0002 if is_flagged else 0.02,
            "global_af": 0.0002 if is_flagged else 0.02,
            "max_af": 0.0008 if is_flagged else 0.05,
            "min_af": 0.0001 if is_flagged else 0.01,
            "highest_frequency_population": "gnomad_nfe" if is_flagged else "gnomad",
            "population_frequency_spread": 0.001 if is_flagged else 0.02,
            "population_freq_summary": "gnomad_nfe=0.0008;gnomad=0.0002"
            if is_flagged
            else "gnomad=0.02;gnomad_afr=0.01",
            "population_outlier_flag": False,
            "variant_class": "SNV",
            "existing_variation": record["input_id"],
            "priority_score": 92 if is_flagged else 41,
            "priority_bucket": "Tier 1" if is_flagged else "Tier 3",
            "review_reasons": reasons,
            "clinically_relevant": is_flagged,
            "vep_status": "ok",
            "warning": "",
        }

    def fake_annotate_variants(records, client, assembly="GRCh38", batch_size=200):
        annotations = [make_annotation(record) for record in records]
        failures = []
        metadata = {
            "assembly": assembly,
            "batch_size": batch_size,
            "batches_sent": 1,
            "failed_batches": 0,
        }
        return annotations, failures, metadata

    monkeypatch.setattr(va, "annotate_variants", fake_annotate_variants)

    args = argparse.Namespace(
        input=str(DEMO_VCF),
        output=str(tmp_path / "out"),
        demo=False,
        assembly="GRCh38",
        batch_size=50,
        cache_dir=str(tmp_path / "cache"),
        no_cache=True,
    )
    result = va.run_pipeline(args)

    output_dir = Path(result["output_dir"])
    assert (output_dir / "report.md").exists()
    assert (output_dir / "tables" / "annotated_variants.tsv").exists()
    repro = output_dir / "reproducibility"
    for name in ("commands.sh", "environment.yml", "checksums.sha256"):
        assert (repro / name).is_file(), name
    lines = (repro / "checksums.sha256").read_text().splitlines()
    labels = {line.split("  ", 1)[1] for line in lines}
    assert {"report.md", "result.json", "tables/annotated_variants.tsv"} <= labels
    for line in lines:
        digest, label = line.split("  ", 1)
        assert not Path(label).is_absolute()
        assert digest == va.sha256_file(output_dir / label), label

    payload = json.loads((output_dir / "result.json").read_text())
    assert payload["skill"] == "variant-annotation"
    assert payload["summary"]["variants_in_vcf"] == 20
    assert payload["summary"]["variants_annotated"] == 20
    assert payload["summary"]["clinically_relevant_findings"] == 3
    assert payload["summary"]["tier_1_variants"] == 3
    assert payload["data"]["files"]["annotated_tsv"] == "tables/annotated_variants.tsv"
    assert len(payload["data"]["top_variants"]) > 0
    assert payload["data"]["summary_tables"]["priority_buckets"]["Tier 1"] == 3
    assert {
        row["input_id"] for row in payload["data"]["flagged_findings"]
    } == flagged_ids

    with (output_dir / "tables" / "annotated_variants.tsv").open() as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        rows = list(reader)
    assert reader.fieldnames == va.ANNOTATED_COLUMNS
    assert len(rows) == 20
    assert rows[0]["priority_bucket"] in {"Tier 1", "Tier 3"}
    assert {
        row["input_id"] for row in rows if row["clinically_relevant"] == "true"
    } == flagged_ids


def test_main_exits_without_input(monkeypatch, capsys):
    monkeypatch.setattr(
        va,
        "parse_args",
        lambda: argparse.Namespace(input=None, demo=False, batch_size=10),
    )
    with pytest.raises(SystemExit) as exc:
        va.main()
    assert exc.value.code == 1
    assert "Provide --input" in capsys.readouterr().err


def test_main_exits_on_pipeline_error(monkeypatch, capsys):
    monkeypatch.setattr(
        va,
        "parse_args",
        lambda: argparse.Namespace(input=str(DEMO_VCF), demo=False, batch_size=10),
    )
    monkeypatch.setattr(
        va, "run_pipeline", lambda args: (_ for _ in ()).throw(RuntimeError("boom"))
    )

    with pytest.raises(SystemExit) as exc:
        va.main()
    assert exc.value.code == 1
    assert "ERROR: boom" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Regression — gnomAD AF must be the global frequency, not the lowest
# subpopulation. SKILL.md: "Clinically relevant rule: ClinVar pathogenic /
# likely pathogenic plus `gnomAD AF < 0.001`" — that rule is about the variant's
# gnomAD allele frequency, so reading the smallest ancestry-group frequency in
# its place makes a globally common variant look rare.
# ---------------------------------------------------------------------------
APOE_RS429358_ENTRY = {
    # VEP REST response shape as recorded in this file's ``vep_entry`` fixture:
    # colocated_variants[].frequencies keyed by ALT base, each holding one
    # key per gnomAD dataset ('gnomade' = exomes global, 'gnomadg' = genomes
    # global) plus per-population keys suffixed with the population code.
    "input": "19 44908684 . T C",
    "id": "rs429358",
    "most_severe_consequence": "missense_variant",
    "transcript_consequences": [
        {
            "transcript_id": "ENST00000252486",
            "gene_symbol": "APOE",
            "gene_id": "ENSG00000130203",
            "consequence_terms": ["missense_variant"],
            "impact": "MODERATE",
            "canonical": 1,
        }
    ],
    "colocated_variants": [
        {
            "id": "rs429358",
            "clin_sig": ["pathogenic", "risk_factor"],
            "frequencies": {
                "C": {
                    "gnomade": 0.1500,
                    "gnomade_nfe": 0.1430,
                    "gnomade_eas": 0.0920,
                    "gnomade_asj": 0.0008,
                }
            },
        }
    ],
}

APOE_RS429358_RECORD = {
    "input_id": "19 44908684 . T C",
    "chrom": "19",
    "pos": 44908684,
    "ref": "T",
    "alt": "C",
    "genotype": "0/1",
}


def test_gnomad_af_is_the_global_frequency_not_the_lowest_subpopulation():
    freqs = va.extract_frequency_fields(APOE_RS429358_ENTRY, "C")
    assert freqs["gnomad_af"] == pytest.approx(0.1500)
    # The smallest subpopulation frequency is still reported, under min_af.
    assert freqs["min_af"] == pytest.approx(0.0008)


def test_a_globally_common_variant_is_not_called_rare():
    annotation = va.normalize_annotation(APOE_RS429358_RECORD, APOE_RS429358_ENTRY)
    assert annotation["is_rare"] is False


def test_a_globally_common_pathogenic_variant_is_not_tier_1():
    annotation = va.normalize_annotation(APOE_RS429358_RECORD, APOE_RS429358_ENTRY)
    assert annotation["clinically_relevant"] is False
    assert annotation["priority_bucket"] != "Tier 1"


def test_gnomad_genomes_global_is_used_when_exomes_is_absent():
    entry = json.loads(json.dumps(APOE_RS429358_ENTRY))
    freqs_block = entry["colocated_variants"][0]["frequencies"]["C"]
    freqs_block.pop("gnomade")
    freqs_block["gnomadg"] = 0.1490
    assert va.extract_frequency_fields(entry, "C")["gnomad_af"] == pytest.approx(0.1490)


@given(
    global_af=st.floats(0.0, 1.0),
    subpop_afs=st.lists(st.floats(0.0, 1.0), min_size=1, max_size=6),
)
@example(global_af=0.15, subpop_afs=[0.143, 0.092, 0.0008])
def test_subpopulation_frequencies_never_replace_the_global_one(
    global_af, subpop_afs
):
    pops = ["afr", "amr", "asj", "eas", "nfe", "sas"]
    block = {"gnomade": global_af}
    for pop, af in zip(pops, subpop_afs):
        block[f"gnomade_{pop}"] = af
    entry = {"colocated_variants": [{"frequencies": {"C": block}}]}
    assert va.extract_frequency_fields(entry, "C")["gnomad_af"] == global_af


# ---------------------------------------------------------------------------
# A ClinVar record whose submitters disagree must not reach Tier 1.
#
# classify_clinvar_bucket's ordered match puts "conflict" first, so a record
# that carries the token buckets as `conflicting`. is_clinically_relevant read
# has_pathogenic_clinvar instead of the bucket, so the same row came out
# `clinvar_bucket=conflicting` and `priority_bucket=Tier 1` with review reason
# `rare_pathogenic_clinvar` at the same time: the headline was taken from the
# reading ClinVar itself disowns. The sibling engine in
# skills/clinical-variant-reporter/acmg_engine.py withholds PS1/PP5/BP6 on
# exactly these two shapes (ClinVarAssertion.is_conflicting), and this skill
# now agrees with it.
#
# Proved over the whole enumerated space in
# formal/lean/ClawBio/VariantAnn/Rules.lean.
# ---------------------------------------------------------------------------
CONFLICTING_SIGNIFICANCES = [
    "Conflicting_interpretations_of_pathogenicity;Pathogenic",
    "Conflicting_classifications_of_pathogenicity;Likely_pathogenic",
    # VEP aggregates every ClinVar record at the site into one clin_sig list
    # and extract_clinvar_fields joins it with ";", so both directions can
    # arrive with no conflicting token at all.
    "Benign;Pathogenic",
    "benign/pathogenic",
]


@pytest.mark.parametrize("significance", CONFLICTING_SIGNIFICANCES)
def test_conflicting_clinvar_is_never_bucketed_pathogenic(significance):
    assert va.classify_clinvar_bucket(significance) == "conflicting"


@pytest.mark.parametrize("significance", CONFLICTING_SIGNIFICANCES)
def test_conflicting_clinvar_is_never_clinically_relevant(significance):
    annotation = {"gnomad_af": 4e-06, "clinvar_significance": significance}
    assert va.is_clinically_relevant(annotation) is False


@pytest.mark.parametrize("significance", CONFLICTING_SIGNIFICANCES)
def test_conflicting_clinvar_never_reaches_tier_1(significance):
    annotation = {
        "impact_tier": "HIGH",
        "clinvar_significance": significance,
        "clinvar_bucket": va.classify_clinvar_bucket(significance),
        "gnomad_af": 4e-06,
        "is_rare": True,
        "population_outlier_flag": False,
        "consequence_severity_rank": 3,
    }
    annotation["clinically_relevant"] = va.is_clinically_relevant(annotation)
    _score, bucket, reasons = va.compute_priority(annotation)
    assert bucket != "Tier 1"
    assert "rare_pathogenic_clinvar" not in reasons
    assert "conflicting" in reasons


def test_an_undisputed_pathogenic_record_still_reaches_tier_1():
    """The guard is not blanket caution: a clean record is unaffected."""
    annotation = {
        "impact_tier": "HIGH",
        "clinvar_significance": "Pathogenic/Likely_pathogenic",
        "clinvar_bucket": va.classify_clinvar_bucket("Pathogenic/Likely_pathogenic"),
        "gnomad_af": 4e-06,
        "is_rare": True,
        "population_outlier_flag": False,
        "consequence_severity_rank": 3,
    }
    annotation["clinically_relevant"] = va.is_clinically_relevant(annotation)
    assert annotation["clinvar_bucket"] == "pathogenic_or_likely_pathogenic"
    _score, bucket, reasons = va.compute_priority(annotation)
    assert bucket == "Tier 1"
    assert "rare_pathogenic_clinvar" in reasons


# ---------------------------------------------------------------------------
# A worse consequence must not be triaged below a milder one.
#
# compute_priority's Tier 2 test reads impact_tier in {"HIGH", "MODERATE"} and
# its Tier 3 test read impact_tier in {"LOW", "MODERATE"}. HIGH was in the
# first set and not the second, so a variant that qualified for neither Tier 1
# nor Tier 2 fell past Tier 3 to Tier 4 at HIGH impact while the same variant
# at MODERATE impact stopped at Tier 3 -- even though the HIGH row carries the
# higher priority_score, which is what the report sorts on. One row therefore
# scored 77 and was labelled Tier 4 beside a row that scored 67 and was
# labelled Tier 3.
#
# Proved over the whole enumerated space in
# formal/lean/ClawBio/VariantAnn/Rules.lean
# (tierRankIsMonotoneInImpact, tierAgreesWithTheScoreOrder).
# ---------------------------------------------------------------------------
IMPACT_ORDER = ["UNKNOWN", "MODIFIER", "LOW", "MODERATE", "HIGH"]
TIER_RANK = {"Tier 4": 0, "Tier 3": 1, "Tier 2": 2, "Tier 1": 3}


def _priority_for(impact: str, significance: str, gnomad_af: float | None):
    annotation = {
        "impact_tier": impact,
        "clinvar_significance": significance,
        "clinvar_bucket": va.classify_clinvar_bucket(significance),
        "gnomad_af": gnomad_af,
        "is_rare": va.is_rare_variant(gnomad_af),
        "population_outlier_flag": False,
        "consequence_severity_rank": 3,
    }
    annotation["clinically_relevant"] = va.is_clinically_relevant(annotation)
    return va.compute_priority(annotation)


@pytest.mark.parametrize(
    "significance", ["Benign", "Likely_benign", "Pathogenic", "risk_factor", ""]
)
@pytest.mark.parametrize("gnomad_af", [None, 4e-06, 0.15])
def test_a_worse_impact_is_never_triaged_lower(significance, gnomad_af):
    tiers = [
        TIER_RANK[_priority_for(impact, significance, gnomad_af)[1]]
        for impact in IMPACT_ORDER
    ]
    assert tiers == sorted(tiers), dict(zip(IMPACT_ORDER, tiers))


def test_a_higher_score_is_never_put_in_a_lower_tier():
    """Among variants that differ only in impact, the number and the label agree.

    An earlier version of this test compared every row with every other row.
    That statement is wrong and was corrected rather than patched around: the
    score carries a +20 rarity bonus that the tier reads only in combination
    with the impact, so a rare MODIFIER variant scores 67 and is Tier 4 beside
    a common LOW variant that scores 57 and is Tier 3. Those are two different
    variants and the tier was never a function of the score. What the tier
    must not do is disagree with the score about *the same variant seen at a
    worse impact*, which is what it did.
    """
    bad = []
    for significance in ["Benign", "Likely_benign", "Pathogenic", "risk_factor", ""]:
        for af in [None, 4e-06, 0.15]:
            rows = [
                (impact,) + _priority_for(impact, significance, af)[:2]
                for impact in IMPACT_ORDER
            ]
            for a in rows:
                for b in rows:
                    if a[1] > b[1] and TIER_RANK[a[2]] < TIER_RANK[b[2]]:
                        bad.append((significance, af, a, b))
    assert bad == [], bad[:5]


def test_a_genuine_zero_global_frequency_is_not_replaced():
    """`global_af` 0.0 is a measurement, not a missing value.

    `global_af` was built with `population_freqs.get("gnomad") or
    population_freqs.get("af") or population_freqs.get("gnomad_af")`. 0.0 is
    falsy, so a variant gnomAD genuinely reports at frequency zero had its
    global_af column filled from whichever label came next -- 0.42 here, which
    belongs to a different dataset. Same defect class as finding 2 of
    formal/audits/clinical-variant-skills.md: one frequency read off another.
    """
    entry = {"colocated_variants": [{"frequencies": {"T": {"gnomad": 0.0, "af": 0.42}}}]}
    freqs = va.extract_frequency_fields(entry, "T")
    assert freqs["gnomad_af"] == 0.0
    assert freqs["global_af"] == 0.0


def test_global_af_still_falls_back_when_gnomad_is_absent():
    """The guard is not blanket caution: a genuinely absent label still falls
    through to the next one."""
    entry = {"colocated_variants": [{"frequencies": {"T": {"af": 0.42}}}]}
    assert va.extract_frequency_fields(entry, "T")["global_af"] == pytest.approx(0.42)
