"""
Sample API - Interface for querying ENA samples
"""

import logging
from typing import Any, Dict, List, Optional

from .client import ENAClient

logger = logging.getLogger(__name__)


class SampleAPI:
    """
    API client for ENA sample queries

    Provides methods to search and retrieve sample metadata
    """

    def __init__(self, client: ENAClient):
        """
        Initialize Sample API

        Args:
            client: ENAClient instance for making requests
        """
        self.client = client

    def search(
        self,
        query: str,
        fields: Optional[List[str]] = None,
        limit: int = 100,
        offset: int = 0,
        format: str = "json",
    ) -> Dict[str, Any]:
        """
        Search for samples

        Args:
            query: Search query (e.g., "Mpox", "coronavirus")
            fields: Fields to return
            limit: Maximum results
            offset: Result offset
            format: Response format

        Returns:
            Dictionary with search results
        """
        default_fields = ["acc", "description", "name", "taxonomy"] if not fields else fields

        return self.client.search(
            query=query,
            service="sample",
            fields=default_fields,
            limit=limit,
            offset=offset,
            format=format,
        )

    def get_by_accession(
        self,
        accession: str,
        format: str = "json",
    ) -> Dict[str, Any]:
        """
        Get sample by accession number

        Args:
            accession: Sample accession (e.g., SAMN12345678)
            format: Response format

        Returns:
            Sample data
        """
        logger.info(f"Fetching sample: {accession}")
        return self.client.get_by_accession(accession, format)

    def browse(
        self,
        organism: Optional[str] = None,
        country: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Browse samples with filters

        Args:
            organism: Filter by organism
            country: Filter by country
            date_from: Filter by submission date (from)
            date_to: Filter by submission date (to)
            limit: Maximum results

        Returns:
            Filtered sample list
        """
        query_parts = []

        if organism:
            query_parts.append(f"organism:{organism}")
        if country:
            query_parts.append(f"country:{country}")
        if date_from:
            query_parts.append(f"submission_date:[{date_from} TO *]")
        if date_to:
            query_parts.append(f"submission_date:[* TO {date_to}]")

        query = " AND ".join(query_parts) if query_parts else "*"

        return self.search(query, limit=limit)
