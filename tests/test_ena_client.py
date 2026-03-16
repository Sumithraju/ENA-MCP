"""
Tests for ENA Client module
"""

import pytest
from src.ena_api.client import ENAClient
from src.utils.validators import validate_accession, validate_query


class TestENAClient:
    """Test cases for ENAClient"""

    def test_client_initialization(self):
        """Test basic client initialization"""
        client = ENAClient()
        assert client is not None
        assert client.timeout == 30
        assert client.max_retries == 3

    def test_client_with_credentials(self):
        """Test client initialization with credentials"""
        client = ENAClient(username="test_user", password="test_pass")
        assert client.username == "test_user"
        assert client.password == "test_pass"

    def test_client_health_check(self):
        """Test health check method"""
        client = ENAClient()
        # Mock health check for testing
        # In real tests, we'd use mocking to avoid actual API calls
        assert hasattr(client, 'health_check')
        assert callable(client.health_check)

    def test_client_context_manager(self):
        """Test client as context manager"""
        with ENAClient() as client:
            assert client is not None


class TestValidators:
    """Test cases for validators"""

    def test_validate_sample_accession(self):
        """Test sample accession validation"""
        valid, acc_type = validate_accession("SAMN12345678")
        assert valid is True
        assert acc_type == "sample"

    def test_validate_study_accession(self):
        """Test study accession validation"""
        valid, acc_type = validate_accession("PRJNA12345678")
        assert valid is True
        assert acc_type == "study"

    def test_validate_run_accession(self):
        """Test run accession validation"""
        valid, acc_type = validate_accession("SRR12345678")
        assert valid is True
        assert acc_type == "run"

    def test_invalid_accession(self):
        """Test invalid accession"""
        valid, acc_type = validate_accession("INVALID123")
        assert valid is False

    def test_validate_query(self):
        """Test query validation"""
        valid, error = validate_query("Mpox")
        assert valid is True
        assert error == ""

    def test_query_too_short(self):
        """Test query that's too short"""
        valid, error = validate_query("")
        assert valid is False
        assert len(error) > 0

    def test_query_dangerous_chars(self):
        """Test query with dangerous characters"""
        valid, error = validate_query("test; DROP TABLE")
        assert valid is False
        assert len(error) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
