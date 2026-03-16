"""
Data formatters for different output formats
"""

import json
import logging
from io import StringIO
from typing import Any, Dict, List

import pandas as pd

logger = logging.getLogger(__name__)


def format_json(data: Any) -> str:
    """
    Format data as JSON

    Args:
        data: Data to format

    Returns:
        JSON string
    """
    try:
        return json.dumps(data, indent=2, default=str)
    except Exception as e:
        logger.error(f"Error formatting as JSON: {e}")
        raise


def format_csv(data: List[Dict[str, Any]]) -> str:
    """
    Format data as CSV

    Args:
        data: List of dictionaries to format

    Returns:
        CSV string
    """
    try:
        if not data:
            return ""

        df = pd.DataFrame(data)
        output = StringIO()
        df.to_csv(output, index=False)
        return output.getvalue()

    except Exception as e:
        logger.error(f"Error formatting as CSV: {e}")
        raise


def format_excel(data: List[Dict[str, Any]], filename: str) -> None:
    """
    Format data as Excel file

    Args:
        data: List of dictionaries to format
        filename: Output filename
    """
    try:
        if not data:
            logger.warning("No data to export to Excel")
            return

        df = pd.DataFrame(data)
        df.to_excel(filename, index=False)
        logger.info(f"Excel file created: {filename}")

    except Exception as e:
        logger.error(f"Error formatting as Excel: {e}")
        raise


def format_summary(
    data: Dict[str, Any],
    title: str = "Summary Report",
    max_items: int = 10,
) -> str:
    """
    Format data as a human-readable summary

    Args:
        data: Data to summarize
        title: Report title
        max_items: Maximum items to show

    Returns:
        Formatted summary string
    """
    summary = f"\n{'='*50}\n{title}\n{'='*50}\n\n"

    if isinstance(data, dict):
        for key, value in list(data.items())[:max_items]:
            if isinstance(value, (list, dict)):
                summary += f"{key}: {len(value)} items\n"
            else:
                summary += f"{key}: {value}\n"

    summary += f"\n{'='*50}\n"
    return summary
