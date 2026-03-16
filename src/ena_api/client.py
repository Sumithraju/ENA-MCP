"""
Base ENA API Client for interacting with ENA REST services

This module provides the base client for making requests to ENA REST APIs
including Webin-REST, Webin-Report, and EBI Search services.
"""

import logging
import os
from typing import Any, Dict, Optional
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class ENAClient:
    """
    Base client for interacting with ENA REST APIs

    Supports:
    - ENA Browser REST API
    - Webin-REST (authenticated)
    - Webin-Report (authenticated)
    - EBI Search Service
    """

    # API Base URLs
    ENA_API_BASE = "https://www.ebi.ac.uk/ena"
    EBI_SEARCH_BASE = "https://www.ebi.ac.uk/ebisearch/ws/rest"

    # API Endpoints
    ENDPOINTS = {
        "sample_search": "/sra-sample",
        "study_search": "/sra-study",
        "run_search": "/sra-run",
        "experiment_search": "/sra-experiment",
    }

    def __init__(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        Initialize the ENA API Client

        Args:
            username: Webin username for authenticated requests
            password: Webin password for authenticated requests
            timeout: Request timeout in seconds (default: 30)
            max_retries: Maximum number of retries for failed requests (default: 3)
        """
        self.username = username or os.getenv("ENA_WEBIN_USERNAME")
        self.password = password or os.getenv("ENA_WEBIN_PASSWORD")
        self.timeout = timeout
        self.max_retries = max_retries

        # Create session with retry strategy
        self.session = self._create_session()

        logger.info("ENA Client initialized")

    def _create_session(self) -> requests.Session:
        """
        Create a requests session with retry strategy

        Returns:
            Configured requests Session
        """
        session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Add authentication if provided
        if self.username and self.password:
            session.auth = (self.username, self.password)

        return session

    def search(
        self,
        query: str,
        service: str = "sample",
        fields: Optional[list[str]] = None,
        format: str = "json",
        limit: int = 100,
        offset: int = 0,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Perform a search query on ENA

        Args:
            query: Search query string
            service: Service to search (sample, study, run, experiment)
            fields: List of fields to return (default: all)
            format: Response format (json, xml, csv)
            limit: Maximum number of results (default: 100)
            offset: Result offset for pagination (default: 0)
            **kwargs: Additional query parameters

        Returns:
            Dictionary containing search results
        """
        endpoint = self.ENDPOINTS.get(f"{service}_search")
        if not endpoint:
            raise ValueError(f"Unknown service: {service}")

        url = urljoin(self.EBI_SEARCH_BASE, endpoint)

        params = {
            "query": query,
            "format": format,
            "size": limit,
            "start": offset,
        }

        if fields:
            params["fields"] = ",".join(fields)

        params.update(kwargs)

        try:
            logger.debug(f"Searching {service}: {query}")
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()

            if format == "json":
                return response.json()
            else:
                return {"data": response.text, "format": format}

        except requests.exceptions.RequestException as e:
            logger.error(f"Search request failed: {e}")
            raise

    def get_by_accession(
        self,
        accession: str,
        format: str = "json",
    ) -> Dict[str, Any]:
        """
        Get record by accession number

        Args:
            accession: ENA accession number (e.g., SAMN12345678)
            format: Response format (json, xml)

        Returns:
            Dictionary containing the record data
        """
        # TODO: Implement accession lookup using ENA API
        logger.info(f"Getting record for accession: {accession}")
        pass

    def download_report(
        self,
        query: str,
        report_type: str = "full",
        fields: Optional[list[str]] = None,
    ) -> bytes:
        """
        Download a report from Webin-Report service

        Args:
            query: Query to generate report for
            report_type: Type of report (full, condensed)
            fields: Fields to include in report

        Returns:
            Report data as bytes
        """
        # TODO: Implement report download using Webin-Report API
        logger.info(f"Downloading report for query: {query}")
        pass

    def health_check(self) -> bool:
        """
        Check if ENA API services are accessible

        Returns:
            True if services are accessible, False otherwise
        """
        try:
            response = self.session.get(
                urljoin(self.ENA_API_BASE, "/"),
                timeout=self.timeout,
            )
            is_healthy = response.status_code == 200
            logger.info(f"ENA API health check: {'OK' if is_healthy else 'FAILED'}")
            return is_healthy
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    def close(self) -> None:
        """Close the session and release resources"""
        self.session.close()
        logger.info("ENA Client closed")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
