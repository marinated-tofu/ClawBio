#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

from clawbio.common.report import Dataset, write_result_json
from clawbio.common.reproducibility import (
    ReproCommand,
    ReproPath,
    write_checksums,
    write_environment_yml,
    write_portable_commands_sh,
    write_ro_crate,
)


SKILL_DIR = Path(__file__).resolve().parent
REPO_ROOT = SKILL_DIR.parents[1]
#: Kept in step with the SKILL.md frontmatter `metadata.version`.
SKILL_VERSION = "0.2.0"

#: Synthetic cached response bundle, so --demo needs no network and is
#: deterministic. A live demo produced a report of Nones on any machine without
#: access to the four services, and could never be snapshotted.
DEMO_CACHE = SKILL_DIR / "reference" / "demo_evidence.json"

DISCLAIMER = (
    "ClawBio is a research and educational tool. It is not a medical device and does not "
    "provide clinical diagnoses. Consult a healthcare professional before making any "
    "medical decisions."
)

SOURCE_BLOCKS = {
    "target_summary": "UniProt",
    "disease_association": "Open Targets",
    "literature": "PubMed",
    "trials": "ClinicalTrials.gov",
}

#: What each source is reached at, for the result.json dataset record.
SOURCE_NAMESPACES = {
    "target_summary": "https://rest.uniprot.org",
    "disease_association": "https://api.platform.opentargets.org",
    "literature": "https://eutils.ncbi.nlm.nih.gov",
    "trials": "https://clinicaltrials.gov",
}

#: HGNC symbols are letters, digits, hyphens, dots and underscores. The symbol is
#: interpolated into a UniProt query string, so a value carrying a space, a colon
#: or a wildcard would silently change which entry is returned while the report
#: still names the symbol the user asked for.
GENE_SYMBOL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,30}$")


def validate_gene_symbol(gene: str) -> str:
    if not isinstance(gene, str) or not GENE_SYMBOL_RE.match(gene.strip()):
        raise ValueError(
            f"Not a usable gene symbol: {gene!r}. Give one HGNC symbol made of letters, "
            "digits, hyphens, dots or underscores (for example IL6R or HLA-DRB1)."
        )
    return gene.strip()


def parse_args() -> tuple[argparse.ArgumentParser, argparse.Namespace]:
    parser = argparse.ArgumentParser(
        description="Aggregate public target-level evidence across omics and translational sources."
    )
    parser.add_argument("--gene", type=str, help="Gene or target symbol")
    parser.add_argument(
        "--input", type=str,
        help="JSON query file with gene, and optionally disease/max_papers/max_trials",
    )
    parser.add_argument(
        "--cached", type=str,
        help="Replay a saved evidence bundle instead of querying the live services",
    )
    parser.add_argument("--disease", type=str, help="Optional disease term")
    parser.add_argument("--output", type=str, required=True, help="Output directory")
    parser.add_argument("--max-papers", type=int, default=5, help="Maximum number of PubMed hits")
    parser.add_argument("--max-trials", type=int, default=5, help="Maximum number of trial hits")
    parser.add_argument("--demo", action="store_true", help="Run the built-in demo query")
    return parser, parser.parse_args()


def load_query_file(path: Path) -> dict[str, Any]:
    """Read a query JSON file for --input (the shape of examples/demo_input.json)."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must hold a JSON object with a 'gene' key.")
    if not payload.get("gene"):
        raise ValueError(f"{path} needs a 'gene' key naming the target symbol.")
    return payload


def validate_args(args: argparse.Namespace) -> None:
    if not args.demo and not args.gene and not args.input and not args.cached:
        raise ValueError("Provide --gene, --input <query.json>, --cached <bundle.json>, or --demo.")
    if args.max_papers < 1 or args.max_papers > 20:
        raise ValueError("--max-papers must be between 1 and 20.")
    if args.max_trials < 1 or args.max_trials > 20:
        raise ValueError("--max-trials must be between 1 and 20.")


def safe_request_json(
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout: int = 30,
) -> dict[str, Any] | None:
    try:
        response = requests.request(method, url, params=params, json=json_body, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        print(f"[WARN] {method} {url} failed: {exc}", file=sys.stderr)
        return None


def fetch_uniprot_summary(gene: str) -> dict[str, Any]:
    gene = validate_gene_symbol(gene)
    url = "https://rest.uniprot.org/uniprotkb/search"
    params = {
        "query": f"gene_exact:{gene} AND reviewed:true AND organism_id:9606",
        "format": "json",
        "size": 1,
    }
    data = safe_request_json("GET", url, params=params)

    if data is None:
        return {"status": "unavailable", "gene": gene}
    if not data.get("results"):
        return {"status": "no_result", "gene": gene}

    entry = data["results"][0]
    protein_desc = (
        entry.get("proteinDescription", {})
        .get("recommendedName", {})
        .get("fullName", {})
        .get("value")
    )

    organism = entry.get("organism", {}).get("scientificName")
    primary_accession = entry.get("primaryAccession")
    uni_name = entry.get("uniProtkbId")

    return {
        "status": "ok",
        "gene": gene,
        "primary_accession": primary_accession,
        "uniprot_id": uni_name,
        "protein_name": protein_desc,
        "organism": organism,
    }


def fetch_pubmed_hits(gene: str, disease: str | None, max_papers: int) -> dict[str, Any]:
    term = gene if not disease else f"{gene} AND {disease}"
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    search_params = {
        "db": "pubmed",
        "term": term,
        "retmode": "json",
        "retmax": max_papers,
        "sort": "pub date",
        # NCBI's E-utilities usage policy asks automated clients to identify
        # themselves; unidentified clients are throttled first. Generic name
        # only - nothing about the user goes into the request.
        "tool": "clawbio",
    }
    search_data = safe_request_json("GET", search_url, params=search_params)

    if search_data is None:
        return {"status": "unavailable", "items": []}

    pmids = search_data.get("esearchresult", {}).get("idlist", [])
    if not pmids:
        return {"status": "no_result", "items": []}

    summary_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    summary_params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "json",
        "tool": "clawbio",
    }
    summary_data = safe_request_json("GET", summary_url, params=summary_params)
    if summary_data is None:
        return {"status": "unavailable", "items": []}

    results = []
    for pmid in pmids:
        item = summary_data.get("result", {}).get(pmid, {})
        if not item:
            continue
        results.append(
            {
                "pmid": pmid,
                "title": item.get("title"),
                "pubdate": item.get("pubdate"),
                "source": item.get("source"),
            }
        )
    return {"status": "ok" if results else "no_result", "items": results}


def fetch_open_targets_evidence(gene: str, disease: str | None) -> dict[str, Any]:
    if not disease:
        return {"status": "skipped", "reason": "No disease term provided."}

    url = "https://api.platform.opentargets.org/api/v4/graphql"

    # Step 1: resolve IDs via search
    search_query = """
    query Search($geneText: String!, $diseaseText: String!) {
      geneResult: search(queryString: $geneText, entityNames: ["target"], page: {index: 0, size: 1}) {
        hits { id }
      }
      diseaseResult: search(queryString: $diseaseText, entityNames: ["disease"], page: {index: 0, size: 1}) {
        hits { id }
      }
    }
    """
    search_data = safe_request_json("POST", url, json_body={"query": search_query, "variables": {"geneText": gene, "diseaseText": disease}})

    if not search_data or "data" not in search_data:
        return {"status": "unavailable", "gene": gene, "disease": disease}

    target_id = ((search_data["data"].get("geneResult") or {}).get("hits") or [{}])[0].get("id")
    disease_id = ((search_data["data"].get("diseaseResult") or {}).get("hits") or [{}])[0].get("id")

    base = {
        "gene_query": gene,
        "disease_query": disease,
        "target_resolved": bool(target_id),
        "disease_resolved": bool(disease_id),
        "matched_target": None,
        "matched_disease": None,
    }
    if not target_id and not disease_id:
        return {**base, "status": "no_result"}

    # Step 2: enrich with structured target/disease data
    enrich_query = """
    query Enrich($ensemblId: String!, $efoId: String!) {
      target(ensemblId: $ensemblId) { id approvedSymbol approvedName biotype }
      disease(efoId: $efoId) { id name description }
    }
    """
    enrich_data = safe_request_json("POST", url, json_body={"query": enrich_query, "variables": {"ensemblId": target_id or "", "efoId": disease_id or ""}})

    enrich = (enrich_data or {}).get("data") or {}
    base["matched_target"] = enrich.get("target")
    base["matched_disease"] = enrich.get("disease")

    # Status reflects both halves. Returning "ok" when only the disease resolved
    # showed a matched disease beside a null target, which reads as a successful
    # gene-disease lookup when the gene was never found.
    if base["matched_target"] and base["matched_disease"]:
        status = "ok"
    elif base["matched_target"] or base["matched_disease"]:
        status = "partial"
    else:
        status = "no_result"
    return {**base, "status": status}


def fetch_trials(gene: str, disease: str | None, max_trials: int) -> dict[str, Any]:
    query = gene if not disease else f"{gene} {disease}"
    url = "https://clinicaltrials.gov/api/v2/studies"
    params = {
        "query.term": query,
        "pageSize": max_trials,
        "format": "json",
    }
    data = safe_request_json("GET", url, params=params)

    if data is None:
        return {"status": "unavailable", "items": []}

    results = []
    for study in data.get("studies", []):
        proto = study.get("protocolSection", {})
        id_mod = proto.get("identificationModule", {})
        status_mod = proto.get("statusModule", {})
        design_mod = proto.get("designModule", {})
        results.append(
            {
                "nct_id": id_mod.get("nctId"),
                "title": id_mod.get("briefTitle"),
                "status": status_mod.get("overallStatus"),
                "phase": (design_mod.get("phases") or [None])[0],
            }
        )
    return {"status": "ok" if results else "no_result", "items": results}


def load_cached_evidence(path: Path, *, synthetic: bool) -> dict[str, Any]:
    """Read a saved evidence bundle for --demo or --cached."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Cached evidence file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict) or "query" not in payload:
        raise ValueError(f"{path} must hold an evidence bundle with a 'query' block.")
    evidence: dict[str, Any] = {
        "query": {
            "gene": payload["query"].get("gene"),
            "disease": payload["query"].get("disease"),
            "demo_mode": synthetic,
            "synthetic": bool(payload["query"].get("synthetic", synthetic)),
            "source": "cached",
        }
    }
    for block in SOURCE_BLOCKS:
        evidence[block] = payload.get(block) or {"status": "no_result", "items": []}
    return finish_evidence(evidence, cached_from=path.name)


def finish_evidence(evidence: dict[str, Any], *, cached_from: str | None = None) -> dict[str, Any]:
    """Attach the limitations list and the provenance block."""
    limitations = [
        "This tool aggregates public evidence for research triage only.",
        "It does not infer causality from association evidence.",
        "It does not provide clinical recommendations.",
        "Public API availability may affect completeness.",
        "The Open Targets step resolves the gene and the disease to their platform "
        "identifiers and reads back their canonical names; it does not retrieve an "
        "association score, so presence here is not evidence of association strength.",
    ]
    if evidence["query"].get("synthetic"):
        limitations.insert(
            0,
            "SYNTHETIC DEMO: every value below is a placeholder from a cached demo bundle. "
            "No identifier here refers to a real protein, publication or trial.",
        )
    if cached_from:
        limitations.append(
            f"Replayed from the saved bundle {cached_from}; no service was queried in this run."
        )
    for block, label in SOURCE_BLOCKS.items():
        if (evidence.get(block) or {}).get("status") == "unavailable":
            limitations.append(f"{label} was unavailable; that evidence was not assessed.")
    evidence["limitations"] = limitations
    evidence["provenance"] = {
        "sources": list(SOURCE_BLOCKS.values()),
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "version": SKILL_VERSION,
        "mode": "cached" if cached_from else "live",
    }
    return evidence


def unavailable_sources(evidence: dict[str, Any]) -> list[str]:
    return [
        label
        for block, label in SOURCE_BLOCKS.items()
        if (evidence.get(block) or {}).get("status") == "unavailable"
    ]


def build_evidence(args: argparse.Namespace) -> dict[str, Any]:
    if args.demo:
        return load_cached_evidence(DEMO_CACHE, synthetic=True)
    if args.cached:
        return load_cached_evidence(Path(args.cached), synthetic=False)

    gene = validate_gene_symbol(args.gene)
    disease = args.disease

    target_summary = fetch_uniprot_summary(gene)
    disease_association = fetch_open_targets_evidence(gene, disease)
    literature = fetch_pubmed_hits(gene, disease, args.max_papers)
    trials = fetch_trials(gene, disease, args.max_trials)

    return finish_evidence({
        "query": {
            "gene": gene,
            "disease": disease,
            "demo_mode": False,
            "synthetic": False,
            "source": "live",
        },
        "target_summary": target_summary,
        "disease_association": disease_association,
        "literature": literature,
        "trials": trials,
    })


def _describe_match(match: Any, name_key: str) -> str:
    """One readable line for a resolved Open Targets entity."""
    if not isinstance(match, dict) or not match:
        return "not resolved"
    name = match.get(name_key) or match.get("name") or "unnamed"
    identifier = match.get("id") or "no id"
    return f"{name} ({identifier})"


def build_report(evidence: dict[str, Any]) -> str:
    query = evidence["query"]
    target = evidence["target_summary"]
    disease_assoc = evidence["disease_association"]
    literature = evidence["literature"]
    if not isinstance(literature, dict):
        literature = {
            "status": "ok" if literature else "no_result",
            "items": literature or [],
        }
    trials = evidence["trials"]
    if not isinstance(trials, dict):
        trials = {
            "status": "ok" if trials else "no_result",
            "items": trials or [],
        }
    limitations = evidence["limitations"]
    literature_items = literature.get("items") or []
    trial_items = trials.get("items") or []

    lines = ["# Omics-to-Target Evidence Mapper Report", ""]

    if query.get("synthetic"):
        lines += [
            "> **SYNTHETIC DEMO RUN.** Every identifier below is a placeholder from a cached "
            "demo bundle. The gene symbol, accession, PMIDs and NCT number do not refer to "
            "real records, and nothing here is a scientific finding. Run with `--gene` for a "
            "real query.",
            "",
        ]

    dead = unavailable_sources(evidence)
    if dead:
        lines += [
            f"> **{len(dead)} of {len(SOURCE_BLOCKS)} sources were unavailable: "
            f"{', '.join(dead)}.** That evidence was not assessed. An unreachable service is "
            "not the same as a search that found nothing, so do not read any section below as "
            "an absence of evidence for this target.",
            "",
        ]

    lines += [
        "## Source status",
        "",
        "| Source | Status |",
        "|---|---|",
    ]
    for block, label in SOURCE_BLOCKS.items():
        lines.append(f"| {label} | {(evidence.get(block) or {}).get('status', 'unknown')} |")
    lines += [
        "",
        "`ok` retrieved, `no_result` searched and found nothing, `unavailable` could not be "
        "reached, `skipped` not queried (no disease term), `partial` only one of the gene and "
        "the disease resolved.",
        "",
        "## Query",
        f"- Gene: {query.get('gene')}",
        f"- Disease: {query.get('disease')}",
        f"- Demo mode: {query.get('demo_mode')}",
        "",
        "## Target Summary",
        f"- Status: {target.get('status')}",
        f"- UniProt accession: {target.get('primary_accession')}",
        f"- UniProt ID: {target.get('uniprot_id')}",
        f"- Protein name: {target.get('protein_name')}",
        f"- Organism: {target.get('organism')}",
        "",
        "## Disease Association",
        f"- Status: {disease_assoc.get('status')}",
        f"- Gene query: {disease_assoc.get('gene_query')}",
        f"- Disease query: {disease_assoc.get('disease_query')}",
        f"- Matched target: {_describe_match(disease_assoc.get('matched_target'), 'approvedSymbol')}",
        f"- Matched disease: {_describe_match(disease_assoc.get('matched_disease'), 'name')}",
        "- This step resolves identifiers and canonical names; it does not retrieve an "
        "association score.",
        "",
        "## Literature Snapshot",
    ]

    if literature.get("status") == "unavailable":
        lines.append("- PubMed could not be reached; the literature was not searched. This is "
                     "not an absence of publications.")
    elif literature_items:
        for paper in literature_items:
            lines.extend(
                [
                    f"- PMID: {paper.get('pmid')}",
                    f"  - Title: {paper.get('title')}",
                    f"  - Date: {paper.get('pubdate')}",
                    f"  - Source: {paper.get('source')}",
                ]
            )
    else:
        lines.append("- No literature hits found.")

    lines.extend(["", "## Trial Landscape"])
    if trials.get("status") == "unavailable":
        lines.append("- ClinicalTrials.gov could not be reached; the registry was not searched. "
                     "This is not an absence of trials.")
    elif trial_items:
        for trial in trial_items:
            lines.extend(
                [
                    f"- NCT ID: {trial.get('nct_id')}",
                    f"  - Title: {trial.get('title')}",
                    f"  - Status: {trial.get('status')}",
                    f"  - Phase: {trial.get('phase')}",
                ]
            )
    else:
        lines.append("- No trial hits found.")

    lines.extend(["", "## Limitations and Safety Notes"])
    for item in limitations:
        lines.append(f"- {item}")

    provenance = evidence.get("provenance") or {}
    lines.extend(
        [
            "",
            "## Provenance",
            f"- Sources: {', '.join(SOURCE_BLOCKS.values())}",
            f"- Mode: {provenance.get('mode', 'live')}",
            f"- Skill version: {provenance.get('version', SKILL_VERSION)}",
            "",
            "---",
            "",
            f"*{DISCLAIMER}*",
        ]
    )

    return "\n".join(lines) + "\n"


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, content: dict[str, Any]) -> None:
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")


def _source_items(block: Any) -> list[Any]:
    if isinstance(block, dict):
        items = block.get("items")
        return items if isinstance(items, list) else []
    if isinstance(block, list):
        return block
    return []


def _source_status(block: Any) -> str:
    if isinstance(block, dict) and isinstance(block.get("status"), str):
        return block["status"]
    return "ok" if block else "no_result"


def main() -> None:
    parser, args = parse_args()

    try:
        validate_args(args)
        if args.input:
            query = load_query_file(Path(args.input))
            args.gene = query["gene"]
            args.disease = args.disease or query.get("disease")
            if "max_papers" in query:
                args.max_papers = int(query["max_papers"])
            if "max_trials" in query:
                args.max_trials = int(query["max_trials"])
            validate_args(args)
    except (ValueError, TypeError) as exc:
        parser.exit(2, f"error: {exc}\n")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        evidence = build_evidence(args)
    except ValueError as exc:
        parser.exit(2, f"error: {exc}\n")
    report = build_report(evidence)

    evidence_path = output_dir / "evidence.json"
    report_path = output_dir / "report.md"
    metadata_path = output_dir / "metadata.json"

    metadata = {
        "created_at_utc": datetime.now(UTC).isoformat(),
        "query": evidence["query"],
        "sources": evidence["provenance"]["sources"],
        "counts": {
            "literature": len(_source_items(evidence["literature"])),
            "trials": len(_source_items(evidence["trials"])),
        },
        # Every source, not only the two with item lists: without the other two a
        # downstream reader could not tell a failed target lookup from a target
        # with nothing to report.
        "status": {
            block: _source_status(evidence[block]) for block in SOURCE_BLOCKS
        },
        "mode": (evidence.get("provenance") or {}).get("mode", "live"),
        "synthetic": bool(evidence["query"].get("synthetic")),
    }

    write_json(evidence_path, evidence)
    write_text(report_path, report)
    write_json(metadata_path, metadata)
    if args.demo:
        query_args = ["--demo"]
    elif args.cached:
        query_args = ["--cached", shlex.quote(args.cached)]
    else:
        query_args = ["--gene", shlex.quote(args.gene)]
    if not args.demo and not args.cached and args.disease:
        query_args += ["--disease", shlex.quote(args.disease)]
    commands_path = write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py"),
            args=[
                *query_args,
                "--max-papers", str(args.max_papers),
                "--max-trials", str(args.max_trials),
                "--output", ReproPath(output_dir, anchor="output_dir"),
            ],
            comment="Re-run omics-target-evidence-mapper (queries live public APIs; results may differ).",
        ),
        repo_root=REPO_ROOT,
    )
    environment_path = write_environment_yml(
        output_dir,
        env_name="clawbio-omics-target-evidence-mapper",
        pip_deps=["requests", "rocrate"],
    )
    ro_crate_path = write_ro_crate(
        output_dir,
        skill_name="omics-target-evidence-mapper",
        skill_version=SKILL_VERSION,
        script_path="skills/omics-target-evidence-mapper/omics_target_evidence_mapper.py",
        description="Aggregate public target-level evidence across omics and translational sources",
        params={
            "gene": evidence["query"]["gene"],
            "disease": evidence["query"].get("disease", ""),
            "max_papers": args.max_papers,
            "max_trials": args.max_trials,
            "demo": args.demo,
        },
    )
    dead = unavailable_sources(evidence)
    mode = (evidence.get("provenance") or {}).get("mode", "live")
    queried_on = datetime.now(UTC).date().isoformat()
    datasets = [
        Dataset(namespace=SOURCE_NAMESPACES[block], name=label, version=queried_on)
        for block, label in SOURCE_BLOCKS.items()
        if (evidence.get(block) or {}).get("status") not in ("unavailable", "skipped")
    ] or [Dataset(namespace="clawbio", name="no source reached", version=queried_on)]
    result_path = write_result_json(
        output_dir,
        skill="omics-target-evidence-mapper",
        version=SKILL_VERSION,
        summary={
            "gene": evidence["query"]["gene"],
            "disease": evidence["query"].get("disease"),
            "mode": mode,
            "synthetic": bool(evidence["query"].get("synthetic")),
            "sources_unavailable": len(dead),
            "unavailable": dead,
            "literature_hits": len(_source_items(evidence["literature"])),
            "trial_hits": len(_source_items(evidence["trials"])),
        },
        data={block: evidence[block] for block in SOURCE_BLOCKS},
        datasets=datasets,
        status="degraded" if dead else "ok",
        ok=not dead,
    )

    write_checksums(
        [evidence_path, report_path, metadata_path, result_path, commands_path,
         environment_path, ro_crate_path],
        output_dir,
        anchor=output_dir,
    )

    if dead:
        print(
            f"[WARN] {len(dead)} of {len(SOURCE_BLOCKS)} sources were unavailable: "
            f"{', '.join(dead)}. Those sections were not assessed.",
            file=sys.stderr,
        )
    print(f"Done. Output written to: {output_dir}")


if __name__ == "__main__":
    main()
