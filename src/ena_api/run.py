"""
Run API - Interface for querying ENA runs/experiments
"""

import logging
from typing import Any, Dict, List, Optional

from .client import ENAClient

logger = logging.getLogger(__name__)


class RunAPI:
    """
    API client for ENA run queries

    Provides methods to search and retrieve sequence run metadata
    """

    def __init__(self, client: ENAClient):
        """
        Initialize Run API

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
        Search for runs

        Args:
            query: Search query
            fields: Fields to return
            limit: Maximum results
            offset: Result offset
            format: Response format

        Returns:
            Dictionary with search results
        """
        default_fields = (
            ["acc", "sample_accession", "experiment_accession", "instrument_platform"]
            if not fields
            else fields
        )

        return self.client.search(
            query=query,
            service="run",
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
        Get run by accession number

        Args:
            accession: Run accession (e.g., SRR12345678)
            format: Response format

        Returns:
            Run data
        """
        logger.info(f"Fetching run: {accession}")
        return self.client.get_by_accession(accession, format)

    def search_by_sample(
        self,
        sample_accession: str,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Get all runs for a sample

        Args:
            sample_accession: Sample accession number
            limit: Maximum results

        Returns:
            List of runs for the sample
        """
        query = f"sample_accession:{sample_accession}"
        logger.info(f"Fetching runs for sample: {sample_accession}")

        return self.search(query, limit=limit)

    def search_by_study(
        self,
        study_accession: str,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Get all runs for a study

        Args:
            study_accession: Study accession number
            limit: Maximum results

        Returns:
            List of runs in the study
        """
        query = f"study_accession:{study_accession}"
        logger.info(f"Fetching runs for study: {study_accession}")

        return self.search(query, limit=limit)

    def search_by_platform(
        self,
        platform: str,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Search runs by sequencing platform

        Args:
            platform: Sequencing platform (e.g., ILLUMINA, PACBIO)
            limit: Maximum results

        Returns:
            List of runs with specified platform
        """
        query = f"instrument_platform:{platform}"
        logger.info(f"Searching runs by platform: {platform}")

        return self.search(query, limit=limit)
