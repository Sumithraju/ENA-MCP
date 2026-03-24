"""
ENA REST API Client — async httpx-based client for ENA Portal, Browser, and EBI Search APIs.

Key findings from real API exploration:
- Browser API: Only returns XML (JSON endpoint returns 404 for most record types)
- Portal API: Main workhorse — returns JSON/TSV, supports field selection, filtering
- EBI Search: Uses domain names like 'sra-sample', 'sra-experiment' (NOT 'ena-sample')
- Portal API has 15 result types: study, sample, read_run, read_experiment, analysis, etc.
- EBI Search wraps all field values in arrays: {"acc": ["SAMEA123"]} — needs normalization
- Portal /returnFields endpoint allows dynamic field discovery per result type
"""

import httpx
import asyncio
import logging
from typing import Any, Optional
from dataclasses import dataclass, field

logger = logging.getLogger("ena_mcp")

# ── ENA API Base URLs ──────────────────────────────────────────────────────────
PORTAL_API_BASE = "https://www.ebi.ac.uk/ena/portal/api"
BROWSER_API_BASE = "https://www.ebi.ac.uk/ena/browser/api"
EBI_SEARCH_BASE = "https://www.ebi.ac.uk/ebisearch/ws/rest"

# Rate limit: ENA docs say 50 req/sec, but we'll be conservative
MAX_CONCURRENT = 10
DEFAULT_TIMEOUT = 30.0


@dataclass
class ENAResponse:
    """Standardized response wrapper that normalizes across all 3 ENA APIs."""
    data: list[dict[str, Any]]
    total_hits: int
    source_api: str           # "portal" | "browser" | "ebi_search"
    query_used: str
    result_type: str          # "study" | "sample" | "read_run" etc.
    fields_returned: list[str]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def summary(self) -> str:
        return f"Found {self.total_hits} {self.result_type} records (showing {len(self.data)})"


class ENAClient:
    """
    Async HTTP client for ENA REST APIs.

    Handles:
    - Connection pooling via httpx.AsyncClient
    - Rate limiting via semaphore (conservative: 10 concurrent requests)
    - Consistent error handling across Portal, Browser, and EBI Search APIs
    - Response normalization (EBI Search arrays → flat values)
    """

    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT,
        max_concurrent: int = MAX_CONCURRENT,
        webin_username: Optional[str] = None,
        webin_password: Optional[str] = None,
    ):
        self._timeout = timeout
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._webin_username = webin_username
        self._webin_password = webin_password
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self._timeout),
                follow_redirects=True,
                headers={"Accept": "application/json"},
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    # ── Portal API ─────────────────────────────────────────────────────────────

    async def portal_search(
        self,
        result_type: str,
        query: str = "",
        fields: Optional[list[str]] = None,
        limit: int = 10,
        offset: int = 0,
        sort_field: Optional[str] = None,
        format: str = "json",
    ) -> ENAResponse:
        """
        Search ENA Portal API.

        This is the most versatile ENA endpoint. Supports:
        - result_type: study, sample, read_run, read_experiment, analysis, assembly, taxon, etc.
        - query: ENA query syntax e.g. 'tax_tree(10244)' for Mpox
        - fields: specific columns to return (use get_available_fields() to discover)

        QUIRK: If no fields specified, Portal returns ONLY the accession column.
        You must explicitly request fields you want.
        """
        params: dict[str, Any] = {
            "result": result_type,
            "format": format,
            "limit": limit,
            "offset": offset,
        }
        if query:
            params["query"] = query
        if fields:
            params["fields"] = ",".join(fields)
        if sort_field:
            params["sortFields"] = sort_field

        client = await self._get_client()
        async with self._semaphore:
            resp = await client.get(f"{PORTAL_API_BASE}/search", params=params)

        if resp.status_code == 204:
            # 204 = no results found (not an error)
            return ENAResponse(
                data=[], total_hits=0, source_api="portal",
                query_used=query, result_type=result_type,
                fields_returned=fields or [],
            )

        resp.raise_for_status()
        data = resp.json()

        return ENAResponse(
            data=data if isinstance(data, list) else [data],
            total_hits=len(data) if isinstance(data, list) else 1,
            source_api="portal",
            query_used=query,
            result_type=result_type,
            fields_returned=fields or list(data[0].keys()) if data else [],
        )

    async def portal_get_fields(self, result_type: str) -> list[dict[str, str]]:
        """
        Discover available fields for a given result type.

        This is KEY for building dynamic tools — agents can ask
        "what fields are available for samples?" before querying.

        Returns: [{"columnId": "age", "description": "Age when...", "type": "text"}, ...]
        """
        client = await self._get_client()
        async with self._semaphore:
            resp = await client.get(
                f"{PORTAL_API_BASE}/returnFields",
                params={"result": result_type, "format": "json"},
            )
        resp.raise_for_status()
        return resp.json()

    async def portal_get_result_types(self) -> list[dict[str, str]]:
        """List all available result types (study, sample, read_run, etc.)."""
        client = await self._get_client()
        async with self._semaphore:
            resp = await client.get(
                f"{PORTAL_API_BASE}/results", params={"format": "json"}
            )
        resp.raise_for_status()
        return resp.json()

    # ── Browser API ────────────────────────────────────────────────────────────

    async def browser_fetch_xml(self, accession: str) -> str:
        """
        Fetch full record XML from Browser API.

        IMPORTANT QUIRK: The Browser API /json/ endpoint returns 404 for most
        record types (samples, studies). Only XML is reliably supported.
        We fetch XML and could parse it, but for MCP tools we prefer Portal API
        for structured data and reserve Browser for full archival records.
        """
        client = await self._get_client()
        async with self._semaphore:
            resp = await client.get(
                f"{BROWSER_API_BASE}/xml/{accession}",
                headers={"Accept": "application/xml"},
            )
        resp.raise_for_status()
        return resp.text

    # ── EBI Search API ─────────────────────────────────────────────────────────

    async def ebi_search(
        self,
        domain: str,
        query: str,
        fields: Optional[list[str]] = None,
        size: int = 10,
        start: int = 0,
    ) -> ENAResponse:
        """
        BM25 text-based search via EBI Search.

        IMPORTANT QUIRKS:
        1. Domain names are NOT intuitive: use 'sra-sample', 'sra-experiment',
           'sra-study', 'sra-run' — NOT 'ena-sample' etc.
        2. Field values are wrapped in arrays: {"acc": ["SAMEA123"]}
           We normalize these to flat values: {"acc": "SAMEA123"}
        3. Good for free-text search ("mpox", "covid respiratory")
           but Portal API is better for structured queries (taxonomy, filters).
        """
        params: dict[str, Any] = {
            "query": query,
            "format": "json",
            "size": size,
            "start": start,
        }
        if fields:
            params["fields"] = ",".join(fields)

        client = await self._get_client()
        async with self._semaphore:
            resp = await client.get(f"{EBI_SEARCH_BASE}/{domain}", params=params)

        resp.raise_for_status()
        raw = resp.json()

        # Normalize EBI Search response format
        entries = raw.get("entries", [])
        normalized = []
        for entry in entries:
            record: dict[str, Any] = {"accession": entry.get("id", entry.get("acc", ""))}
            for key, val in entry.get("fields", {}).items():
                # EBI Search wraps ALL values in arrays — unwrap single values
                if isinstance(val, list) and len(val) == 1:
                    record[key] = val[0]
                elif isinstance(val, list) and len(val) == 0:
                    record[key] = None
                else:
                    record[key] = val
            normalized.append(record)

        return ENAResponse(
            data=normalized,
            total_hits=raw.get("hitCount", len(normalized)),
            source_api="ebi_search",
            query_used=query,
            result_type=domain,
            fields_returned=fields or [],
        )

    # ── EBI Search Domain Discovery ───────────────────────────────────────────

    EBI_SEARCH_DOMAINS = {
        "sample": "sra-sample",
        "experiment": "sra-experiment",
        "study": "sra-study",
        "run": "sra-run",
    }

    @classmethod
    def resolve_ebi_search_domain(cls, friendly_name: str) -> str:
        """
        Map user-friendly names to actual EBI Search domain identifiers.
        Users say 'sample', we need 'sra-sample'.
        """
        normalized = friendly_name.lower().strip()
        if normalized in cls.EBI_SEARCH_DOMAINS:
            return cls.EBI_SEARCH_DOMAINS[normalized]
        # If already a valid domain name, pass through
        if normalized.startswith("sra-"):
            return normalized
        raise ValueError(
            f"Unknown EBI Search domain: '{friendly_name}'. "
            f"Valid options: {list(cls.EBI_SEARCH_DOMAINS.keys())}"
        )
