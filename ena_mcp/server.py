"""
ENA MCP Server — Exposes ENA REST APIs as MCP tools via FastMCP.

This server wraps ENA Portal API, Browser API, and EBI Search to let
AI agents query genomic metadata in a structured, validated way.

Architecture:
  AI Agent (Claude, etc.)
      ↓ MCP Protocol (JSON-RPC over stdio/HTTP)
  FastMCP Server (this file)
      ↓ Validates inputs (Pydantic), routes to correct API
  ENAClient (ena_client.py)
      ↓ httpx async calls with rate limiting
  ENA REST APIs (Portal, Browser, EBI Search)

Design decisions:
- Portal API is the primary data source (structured, JSON, field selection)
- EBI Search is for free-text queries when users don't know accession patterns
- Browser API is for fetching full archival XML records (fallback only)
- Every tool returns a standardized dict with: summary, data, source, metadata
"""

import logging
import os
from typing import Optional
from enum import Enum

from fastmcp import FastMCP

from .ena_client import ENAClient, ENAResponse

logger = logging.getLogger("ena_mcp")

# ── Server Setup ───────────────────────────────────────────────────────────────

mcp = FastMCP(
    name="ENA MCP Server",
    instructions=(
        "You are connected to the European Nucleotide Archive (ENA) — one of the "
        "world's largest repositories of nucleotide sequencing data. Use these tools "
        "to search for studies, samples, runs, and experiments. The Portal API tools "
        "support structured queries (taxonomy IDs, accession filters), while the "
        "text search tool supports free-text queries like 'mpox' or 'covid respiratory'."
    ),
)

# Shared client instance — created on first tool call
_client: Optional[ENAClient] = None


def _get_client() -> ENAClient:
    global _client
    if _client is None:
        _client = ENAClient(
            webin_username=os.getenv("WEBIN_USERNAME"),
            webin_password=os.getenv("WEBIN_PASSWORD"),
        )
    return _client


# ── Enums for validated inputs ─────────────────────────────────────────────────

class ResultType(str, Enum):
    """ENA Portal result types — the most commonly useful subset."""
    study = "study"
    sample = "sample"
    read_run = "read_run"
    read_experiment = "read_experiment"
    analysis = "analysis"
    assembly = "assembly"
    taxon = "taxon"


class SearchDomain(str, Enum):
    """EBI Search domains for free-text queries."""
    sample = "sample"
    study = "study"
    experiment = "experiment"
    run = "run"


class OutputFormat(str, Enum):
    json = "json"
    tsv = "tsv"


# ── Helper: Convert ENAResponse to MCP tool output ────────────────────────────

def _format_response(resp: ENAResponse, format: str = "json") -> dict:
    """
    Convert internal ENAResponse to the standardized MCP tool output format.

    Every tool returns this structure so agents can parse results predictably:
    - summary: human-readable one-liner
    - data: list of records
    - total_hits: total matching (may be > len(data) due to limit)
    - source: which ENA API was used
    - query: what was searched
    - links: useful follow-up URLs
    """
    result = {
        "summary": resp.summary,
        "data": resp.data,
        "total_hits": resp.total_hits,
        "returned_count": len(resp.data),
        "source_api": resp.source_api,
        "query_used": resp.query_used,
        "result_type": resp.result_type,
    }

    # Add helpful links for agents to offer users
    if resp.data and resp.result_type in ("study", "read_study", "analysis_study"):
        accession_key = next(
            (k for k in ("study_accession", "accession") if k in resp.data[0]), None
        )
        if accession_key:
            result["browser_links"] = [
                f"https://www.ebi.ac.uk/ena/browser/view/{r[accession_key]}"
                for r in resp.data[:5]
            ]

    if resp.data and resp.result_type == "sample":
        accession_key = next(
            (k for k in ("sample_accession", "accession") if k in resp.data[0]), None
        )
        if accession_key:
            result["browser_links"] = [
                f"https://www.ebi.ac.uk/ena/browser/view/{r[accession_key]}"
                for r in resp.data[:5]
            ]

    return result


# ══════════════════════════════════════════════════════════════════════════════
# MCP TOOLS
# ══════════════════════════════════════════════════════════════════════════════


@mcp.tool()
async def search_ena(
    query: str,
    result_type: ResultType = ResultType.study,
    fields: Optional[str] = None,
    limit: int = 10,
    offset: int = 0,
) -> dict:
    """
    Search the ENA Portal API using structured queries.

    This is the primary search tool for ENA data. Supports taxonomy-based queries,
    accession filters, date ranges, and field-specific searches.

    Args:
        query: ENA query string. Examples:
            - 'tax_tree(10244)' → all Mpox-related records
            - 'tax_tree(2697049)' → SARS-CoV-2 records
            - 'study_accession="PRJEB1787"' → records for a specific study
            - 'country="Japan" AND tax_tree(10244)' → Mpox samples from Japan
            - '' (empty) → browse all records of the given type
        result_type: Type of ENA record to search. Options:
            study, sample, read_run, read_experiment, analysis, assembly, taxon
        fields: Comma-separated field names to return (e.g. 'study_accession,study_title,center_name').
            If omitted, returns default fields for the result type.
            Use the `list_ena_fields` tool to discover available fields.
        limit: Maximum number of results (1-1000, default 10)
        offset: Pagination offset (default 0)

    Returns:
        Dictionary with summary, data records, total_hits, and browser links.
    """
    # Validate limit
    if limit < 1 or limit > 1000:
        return {"error": "limit must be between 1 and 1000", "error_type": "invalid_input"}

    # Provide sensible default fields per result type
    default_fields = {
        "study": ["study_accession", "study_title", "center_name", "first_public", "study_description"],
        "sample": ["sample_accession", "sample_alias", "description", "tax_id", "scientific_name", "country"],
        "read_run": ["run_accession", "experiment_accession", "instrument_platform", "instrument_model", "library_strategy", "read_count", "base_count"],
        "read_experiment": ["experiment_accession", "experiment_title", "instrument_platform", "library_strategy", "library_source"],
        "analysis": ["analysis_accession", "analysis_title", "analysis_type", "center_name"],
        "assembly": ["accession", "assembly_title", "genome_representation", "assembly_level"],
        "taxon": ["tax_id", "scientific_name", "common_name", "tax_division"],
    }

    field_list = (
        [f.strip() for f in fields.split(",")]
        if fields
        else default_fields.get(result_type.value, [])
    )

    client = _get_client()
    try:
        resp = await client.portal_search(
            result_type=result_type.value,
            query=query,
            fields=field_list,
            limit=limit,
            offset=offset,
        )
        return _format_response(resp)
    except httpx.HTTPStatusError as e:
        return {
            "error": f"ENA Portal API error: {e.response.status_code}",
            "error_type": "upstream_error",
            "detail": e.response.text[:500],
            "suggestion": "Check query syntax. Use list_ena_fields to see valid field names.",
        }
    except Exception as e:
        return {"error": str(e), "error_type": "internal_error"}


@mcp.tool()
async def text_search_ena(
    query: str,
    domain: SearchDomain = SearchDomain.sample,
    size: int = 10,
) -> dict:
    """
    Free-text search across ENA records using EBI Search (BM25 ranking).

    Use this when users provide natural language queries like "mpox", "covid respiratory",
    or "antibiotic resistance". This is better than search_ena for fuzzy/keyword queries
    where users don't know specific taxonomy IDs or accession numbers.

    For precise, structured queries (by taxonomy, accession, date range), prefer search_ena.

    Args:
        query: Free-text search query (e.g. 'mpox', 'marine metagenome', 'CRISPR')
        domain: Which ENA record type to search: sample, study, experiment, run
        size: Number of results (1-100, default 10)

    Returns:
        Dictionary with summary, data records (normalized), and total hit count.
    """
    if size < 1 or size > 100:
        return {"error": "size must be between 1 and 100", "error_type": "invalid_input"}

    # Map friendly domain to actual EBI Search domain
    sra_domain = ENAClient.resolve_ebi_search_domain(domain.value)

    # Default fields per domain
    domain_fields = {
        "sra-sample": ["acc", "description", "name", "TAXON"],
        "sra-study": ["acc", "description", "name"],
        "sra-experiment": ["acc", "description", "name"],
        "sra-run": ["acc", "description"],
    }

    client = _get_client()
    try:
        resp = await client.ebi_search(
            domain=sra_domain,
            query=query,
            fields=domain_fields.get(sra_domain, ["acc", "description"]),
            size=size,
        )
        return _format_response(resp)
    except httpx.HTTPStatusError as e:
        return {
            "error": f"EBI Search error: {e.response.status_code}",
            "error_type": "upstream_error",
            "detail": e.response.text[:500],
        }


@mcp.tool()
async def lookup_accession(
    accession: str,
) -> dict:
    """
    Look up a specific ENA record by its accession number.

    Automatically detects the record type from the accession prefix:
    - PRJEB/PRJNA/PRJD → Study
    - SAM/ERS/SRS/DRS → Sample
    - ERR/SRR/DRR → Run
    - ERX/SRX/DRX → Experiment

    Returns detailed metadata for the record.

    Args:
        accession: ENA accession number (e.g. 'PRJEB1787', 'SAMEA3121481', 'ERR598944')
    """
    accession = accession.strip().upper()

    # Detect type from accession prefix
    prefix_map = {
        "PRJ": ("study", "study_accession", ["study_accession", "study_title", "study_description", "center_name", "first_public", "last_updated"]),
        "ERP": ("study", "study_accession", ["study_accession", "study_title", "study_description", "center_name", "first_public"]),
        "SAM": ("sample", "sample_accession", ["sample_accession", "sample_alias", "description", "tax_id", "scientific_name", "country", "collection_date"]),
        "ERS": ("sample", "sample_accession", ["sample_accession", "sample_alias", "description", "tax_id", "scientific_name", "country"]),
        "SRS": ("sample", "sample_accession", ["sample_accession", "sample_alias", "description", "tax_id", "scientific_name", "country"]),
        "DRS": ("sample", "sample_accession", ["sample_accession", "sample_alias", "description", "tax_id", "scientific_name", "country"]),
        "ERR": ("read_run", "run_accession", ["run_accession", "experiment_accession", "sample_accession", "study_accession", "instrument_platform", "instrument_model", "library_strategy", "read_count", "base_count"]),
        "SRR": ("read_run", "run_accession", ["run_accession", "experiment_accession", "sample_accession", "study_accession", "instrument_platform", "instrument_model", "library_strategy", "read_count", "base_count"]),
        "DRR": ("read_run", "run_accession", ["run_accession", "experiment_accession", "sample_accession", "study_accession", "instrument_platform", "instrument_model", "read_count"]),
        "ERX": ("read_experiment", "experiment_accession", ["experiment_accession", "experiment_title", "instrument_platform", "library_strategy", "library_source"]),
        "SRX": ("read_experiment", "experiment_accession", ["experiment_accession", "experiment_title", "instrument_platform", "library_strategy", "library_source"]),
    }

    matched = None
    for prefix, config in prefix_map.items():
        if accession.startswith(prefix):
            matched = config
            break

    if not matched:
        return {
            "error": f"Unrecognized accession prefix: '{accession[:3]}'. "
                     f"Expected one of: {list(prefix_map.keys())}",
            "error_type": "invalid_input",
        }

    result_type, accession_field, fields = matched

    client = _get_client()
    try:
        resp = await client.portal_search(
            result_type=result_type,
            query=f'{accession_field}="{accession}"',
            fields=fields,
            limit=1,
        )

        if not resp.data:
            return {
                "error": f"No record found for accession '{accession}'",
                "error_type": "not_found",
                "suggestion": f"Verify the accession at https://www.ebi.ac.uk/ena/browser/view/{accession}",
            }

        result = _format_response(resp)
        result["browser_url"] = f"https://www.ebi.ac.uk/ena/browser/view/{accession}"
        return result

    except httpx.HTTPStatusError as e:
        return {
            "error": f"ENA lookup error: {e.response.status_code}",
            "error_type": "upstream_error",
            "detail": e.response.text[:500],
        }


@mcp.tool()
async def list_ena_fields(
    result_type: ResultType = ResultType.sample,
) -> dict:
    """
    Discover available fields for a given ENA result type.

    Use this tool BEFORE using search_ena if you need to know what fields
    are available for filtering or display. This helps compose precise queries.

    Example workflow:
    1. list_ena_fields(result_type="sample") → see available fields
    2. search_ena(query='tax_tree(10244)', result_type='sample',
                  fields='sample_accession,country,collection_date')

    Args:
        result_type: The ENA record type to list fields for.
    """
    client = _get_client()
    try:
        fields = await client.portal_get_fields(result_type.value)
        return {
            "result_type": result_type.value,
            "total_fields": len(fields),
            "fields": [
                {"name": f["columnId"], "description": f.get("description", ""), "type": f.get("type", "")}
                for f in fields
            ],
            "hint": "Use these field names in the 'fields' parameter of search_ena.",
        }
    except httpx.HTTPStatusError as e:
        return {"error": f"Failed to fetch fields: {e.response.status_code}", "error_type": "upstream_error"}


@mcp.tool()
async def get_study_details(
    study_accession: str,
    include_samples: bool = False,
    include_runs: bool = False,
    sample_limit: int = 5,
    run_limit: int = 5,
) -> dict:
    """
    Get comprehensive details for an ENA study, optionally including linked samples and runs.

    This is a COMPOSED tool — it chains multiple ENA API calls into a single
    logical operation, which is exactly what the project spec requires:
    "Composing multiple ENA queries into a single logical operation."

    Example: Get a study with its samples and sequencing runs in one call:
        get_study_details("PRJEB1787", include_samples=True, include_runs=True)

    Args:
        study_accession: Study accession (e.g. 'PRJEB1787', 'ERP004109')
        include_samples: Also fetch samples linked to this study
        include_runs: Also fetch sequencing runs linked to this study
        sample_limit: Max samples to return (1-100)
        run_limit: Max runs to return (1-100)
    """
    study_accession = study_accession.strip()
    client = _get_client()
    result: dict = {"study_accession": study_accession}

    try:
        # 1. Fetch study metadata
        study_resp = await client.portal_search(
            result_type="study",
            query=f'study_accession="{study_accession}"',
            fields=["study_accession", "study_title", "study_description", "center_name",
                     "first_public", "last_updated"],
            limit=1,
        )

        if not study_resp.data:
            return {
                "error": f"Study '{study_accession}' not found",
                "error_type": "not_found",
                "suggestion": f"Check https://www.ebi.ac.uk/ena/browser/view/{study_accession}",
            }

        result["study"] = study_resp.data[0]
        result["browser_url"] = f"https://www.ebi.ac.uk/ena/browser/view/{study_accession}"

        # 2. Optionally fetch linked samples
        if include_samples:
            sample_resp = await client.portal_search(
                result_type="sample",
                query=f'study_accession="{study_accession}"',
                fields=["sample_accession", "sample_alias", "description",
                         "tax_id", "scientific_name", "country"],
                limit=sample_limit,
            )
            result["samples"] = {
                "count": sample_resp.total_hits,
                "data": sample_resp.data,
                "note": f"Showing {len(sample_resp.data)} of {sample_resp.total_hits} samples"
                        if sample_resp.total_hits > len(sample_resp.data) else None,
            }

        # 3. Optionally fetch linked runs
        if include_runs:
            run_resp = await client.portal_search(
                result_type="read_run",
                query=f'study_accession="{study_accession}"',
                fields=["run_accession", "experiment_accession", "instrument_platform",
                         "instrument_model", "library_strategy", "read_count", "base_count"],
                limit=run_limit,
            )
            result["runs"] = {
                "count": run_resp.total_hits,
                "data": run_resp.data,
                "note": f"Showing {len(run_resp.data)} of {run_resp.total_hits} runs"
                        if run_resp.total_hits > len(run_resp.data) else None,
            }

        result["summary"] = (
            f"Study: {result['study'].get('study_title', study_accession)}"
            + (f" | {result['samples']['count']} samples" if include_samples and 'samples' in result else "")
            + (f" | {result['runs']['count']} runs" if include_runs and 'runs' in result else "")
        )

        return result

    except httpx.HTTPStatusError as e:
        return {
            "error": f"ENA API error: {e.response.status_code}",
            "error_type": "upstream_error",
            "detail": e.response.text[:500],
        }


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
