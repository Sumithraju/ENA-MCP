"""
Study API - Interface for querying ENA studies
"""

import logging
from typing import Any, Dict, List, Optional

from .client import ENAClient

logger = logging.getLogger(__name__)


class StudyAPI:
    """
    API client for ENA study queries

    Provides methods to search and retrieve study metadata
    """

    def __init__(self, client: ENAClient):
        """
        Initialize Study API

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
        Search for studies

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
            ["acc", "description", "study_title", "author"]
            if not fields
            else fields
        )

        return self.client.search(
            query=query,
            service="study",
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
        Get study by accession number

        Args:
            accession: Study accession (e.g., PRJNA12345678)
            format: Response format

        Returns:
            Study data
        """
        logger.info(f"Fetching study: {accession}")
        return self.client.get_by_accession(accession, format)

    def get_samples(
        self,
        study_accession: str,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """
        Get all samples for a study

        Args:
            study_accession: Study accession number
            limit: Maximum results

        Returns:
            List of samples in the study
        """
        query = f"study_accession:{study_accession}"
        logger.info(f"Fetching samples for study: {study_accession}")

        return self.client.search(
            query=query,
            service="sample",
            limit=limit,
        )

    def get_runs(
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

        return self.client.search(
            query=query,
            service="run",
            limit=limit,
        )
