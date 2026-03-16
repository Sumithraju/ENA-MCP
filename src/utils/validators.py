"""
Validators for input data and queries
"""

import logging
import re
from typing import Tuple

logger = logging.getLogger(__name__)


# ENA Accession patterns
PATTERNS = {
    "sample": r"^SAM[ND]\d+$",
    "study": r"^PRJ[NEA]\d+$|^ERP\d+$",
    "run": r"^[SDE]RR\d+$",
    "experiment": r"^[SDE]RX\d+$",
    "submission": r"^ERA\d+$",
}


def validate_accession(accession: str) -> Tuple[bool, str]:
    """
    Validate an ENA accession number

    Args:
        accession: Accession number to validate

    Returns:
        Tuple of (is_valid, accession_type)
    """
    accession = accession.strip().upper()

    for acc_type, pattern in PATTERNS.items():
        if re.match(pattern, accession):
            logger.debug(f"Accession {accession} validated as {acc_type}")
            return True, acc_type

    logger.warning(f"Invalid accession format: {accession}")
    return False, "unknown"


def validate_query(query: str, min_length: int = 1, max_length: int = 500) -> Tuple[bool, str]:
    """
    Validate a search query

    Args:
        query: Query string to validate
        min_length: Minimum query length
        max_length: Maximum query length

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not query:
        return False, "Query cannot be empty"

    query = query.strip()

    if len(query) < min_length:
        return False, f"Query must be at least {min_length} character(s)"

    if len(query) > max_length:
        return False, f"Query must not exceed {max_length} characters"

    # Check for potentially dangerous characters
    dangerous_chars = ["<", ">", "&", ";", "|", "$", "`"]
    for char in dangerous_chars:
        if char in query:
            logger.warning(f"Potentially dangerous character '{char}' in query")
            return False, f"Query contains invalid character: {char}"

    logger.debug(f"Query validation passed: {query}")
    return True, ""


def validate_limit(limit: int, min_limit: int = 1, max_limit: int = 10000) -> Tuple[bool, str]:
    """
    Validate a result limit parameter

    Args:
        limit: Limit value
        min_limit: Minimum allowed limit
        max_limit: Maximum allowed limit

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not isinstance(limit, int):
        return False, "Limit must be an integer"

    if limit < min_limit:
        return False, f"Limit must be at least {min_limit}"

    if limit > max_limit:
        return False, f"Limit cannot exceed {max_limit}"

    return True, ""


def validate_format(format: str) -> Tuple[bool, str]:
    """
    Validate output format

    Args:
        format: Output format string

    Returns:
        Tuple of (is_valid, error_message)
    """
    allowed_formats = ["json", "csv", "xml", "excel"]

    if format.lower() not in allowed_formats:
        return False, f"Format must be one of: {', '.join(allowed_formats)}"

    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """
    Validate email address

    Args:
        email: Email address to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    if not re.match(pattern, email):
        return False, "Invalid email format"

    return True, ""
