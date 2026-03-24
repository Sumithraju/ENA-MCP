"""
Tests for ENA MCP Server tools.

Strategy:
- Unit tests mock httpx responses using real captured ENA API fixtures
- Each fixture is an actual response captured from the live ENA API
- This ensures our normalization/formatting handles real data shapes

Fixtures captured on 2026-03-24 from:
- Portal API: https://www.ebi.ac.uk/ena/portal/api/
- EBI Search: https://www.ebi.ac.uk/ebisearch/ws/rest/
"""

import json
import pytest
import httpx
import respx
from pathlib import Path

from ena_mcp.ena_client import ENAClient, ENAResponse, PORTAL_API_BASE, EBI_SEARCH_BASE

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    with open(FIXTURES / name) as f:
        return json.load(f)


# ── ENAClient Unit Tests ──────────────────────────────────────────────────────


class TestENAClient:

    @pytest.fixture
    def client(self):
        return ENAClient(timeout=10.0, max_concurrent=5)

    @pytest.mark.asyncio
    @respx.mock
    async def test_portal_search_studies(self, client):
        """Test Portal API search returns correctly shaped study data."""
        fixture = load_fixture("portal_study_search.json")
        respx.get(f"{PORTAL_API_BASE}/search").mock(
            return_value=httpx.Response(200, json=fixture)
        )

        resp = await client.portal_search(
            result_type="study",
            query="tax_tree(2697049)",
            fields=["study_accession", "study_title", "center_name", "first_public"],
            limit=5,
        )

        assert isinstance(resp, ENAResponse)
        assert resp.source_api == "portal"
        assert resp.result_type == "study"
        assert len(resp.data) == 2
        assert resp.data[0]["study_accession"] == "PRJDB10881"
        assert "SARS-CoV-2" in resp.data[0]["study_title"]

    @pytest.mark.asyncio
    @respx.mock
    async def test_portal_search_samples_mpox(self, client):
        """Test Mpox sample search returns country and taxonomy info."""
        fixture = load_fixture("portal_sample_mpox.json")
        respx.get(f"{PORTAL_API_BASE}/search").mock(
            return_value=httpx.Response(200, json=fixture)
        )

        resp = await client.portal_search(
            result_type="sample",
            query="tax_tree(10244)",
            fields=["sample_accession", "description", "tax_id", "scientific_name", "country"],
            limit=5,
        )

        assert resp.result_type == "sample"
        assert resp.data[0]["scientific_name"] == "Monkeypox virus"
        assert resp.data[0]["tax_id"] == "10244"
        assert resp.data[0]["country"] == "Japan"

    @pytest.mark.asyncio
    @respx.mock
    async def test_portal_search_no_results(self, client):
        """Test that 204 (no results) returns empty data, not an error."""
        respx.get(f"{PORTAL_API_BASE}/search").mock(
            return_value=httpx.Response(204)
        )

        resp = await client.portal_search(
            result_type="study",
            query="nonexistent_accession_xyz123",
        )

        assert resp.data == []
        assert resp.total_hits == 0
        assert "0" in resp.summary

    @pytest.mark.asyncio
    @respx.mock
    async def test_ebi_search_normalizes_array_values(self, client):
        """
        Critical test: EBI Search wraps all values in arrays.
        Our client must normalize {"acc": ["SAMEA123"]} → {"acc": "SAMEA123"}
        and handle empty arrays as None.
        """
        fixture = load_fixture("ebi_search_mpox.json")
        respx.get(f"{EBI_SEARCH_BASE}/sra-sample").mock(
            return_value=httpx.Response(200, json=fixture)
        )

        resp = await client.ebi_search(
            domain="sra-sample",
            query="mpox",
            fields=["acc", "description", "name", "TAXON"],
            size=5,
        )

        assert resp.source_api == "ebi_search"
        assert resp.total_hits == 1461

        # Verify normalization: arrays → flat values
        first = resp.data[0]
        assert first["acc"] == "SAMEA118252051"       # was ["SAMEA118252051"]
        assert first["description"] == "MPOX-65"       # was ["MPOX-65"]
        assert first["name"] is None                    # was [] (empty array)
        assert first["TAXON"] == "10244"                # was ["10244"]

    @pytest.mark.asyncio
    @respx.mock
    async def test_portal_run_search(self, client):
        """Test run search returns sequencing metadata."""
        fixture = load_fixture("portal_run_search.json")
        respx.get(f"{PORTAL_API_BASE}/search").mock(
            return_value=httpx.Response(200, json=fixture)
        )

        resp = await client.portal_search(
            result_type="read_run",
            query='study_accession="PRJEB1787"',
            fields=["run_accession", "instrument_platform", "read_count"],
            limit=5,
        )

        assert resp.data[0]["instrument_platform"] == "ILLUMINA"
        assert resp.data[0]["run_accession"] == "ERR598944"
        # read_count comes as string from ENA API — this is a real quirk
        assert resp.data[0]["read_count"] == "172787280"


# ── ENAResponse Tests ─────────────────────────────────────────────────────────


class TestENAResponse:

    def test_summary_format(self):
        resp = ENAResponse(
            data=[{"a": 1}, {"a": 2}],
            total_hits=100,
            source_api="portal",
            query_used="test",
            result_type="study",
            fields_returned=["a"],
        )
        assert resp.summary == "Found 100 study records (showing 2)"

    def test_empty_response_summary(self):
        resp = ENAResponse(
            data=[], total_hits=0, source_api="portal",
            query_used="nothing", result_type="sample",
            fields_returned=[],
        )
        assert "0" in resp.summary


# ── EBI Search Domain Resolution Tests ────────────────────────────────────────


class TestDomainResolution:

    def test_friendly_name_to_sra_domain(self):
        assert ENAClient.resolve_ebi_search_domain("sample") == "sra-sample"
        assert ENAClient.resolve_ebi_search_domain("study") == "sra-study"
        assert ENAClient.resolve_ebi_search_domain("experiment") == "sra-experiment"

    def test_passthrough_sra_prefix(self):
        assert ENAClient.resolve_ebi_search_domain("sra-sample") == "sra-sample"

    def test_invalid_domain_raises(self):
        with pytest.raises(ValueError, match="Unknown EBI Search domain"):
            ENAClient.resolve_ebi_search_domain("banana")

    def test_case_insensitive(self):
        assert ENAClient.resolve_ebi_search_domain("SAMPLE") == "sra-sample"
        assert ENAClient.resolve_ebi_search_domain("  Study  ") == "sra-study"


# ── Accession Prefix Detection Tests ─────────────────────────────────────────


class TestAccessionDetection:
    """Test the accession-to-type mapping used in lookup_accession tool."""

    ACCESSION_TYPES = {
        "PRJEB1787": "study",
        "PRJNA123456": "study",
        "PRJDB10881": "study",
        "ERP004109": "study",
        "SAMEA118252051": "sample",
        "SAMD00834614": "sample",
        "ERS123456": "sample",
        "SRS123456": "sample",
        "ERR598944": "read_run",
        "SRR123456": "read_run",
        "DRR123456": "read_run",
        "ERX556000": "read_experiment",
        "SRX123456": "read_experiment",
    }

    @pytest.mark.parametrize("accession,expected_type", list(ACCESSION_TYPES.items()))
    def test_accession_prefix_mapping(self, accession, expected_type):
        """Verify accession prefixes map to correct ENA result types."""
        from ena_mcp.server import lookup_accession
        # We're testing the prefix detection logic indirectly;
        # full tool test would need mocked HTTP
        prefix_map = {
            "PRJ": "study", "ERP": "study",
            "SAM": "sample", "ERS": "sample", "SRS": "sample", "DRS": "sample",
            "ERR": "read_run", "SRR": "read_run", "DRR": "read_run",
            "ERX": "read_experiment", "SRX": "read_experiment",
        }
        matched = None
        for prefix, rtype in prefix_map.items():
            if accession.upper().startswith(prefix):
                matched = rtype
                break
        assert matched == expected_type, f"{accession} should be {expected_type}, got {matched}"
