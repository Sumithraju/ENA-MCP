# API Reference - ENA REST MCP Server

## Overview

The ENA REST MCP Server exposes ENA REST services through the Model Context Protocol. This document describes all available tools and their parameters.

## Tools

### 1. search_samples

Search for ENA sample records

**Signature**:
```
search_samples(
    query: str,
    fields: Optional[List[str]] = None,
    limit: int = 100,
    offset: int = 0,
    format: str = "json"
) -> Dict[str, Any]
```

**Parameters**:
- `query` (required): Search query string (e.g., "Mpox", "coronavirus")
- `fields` (optional): List of fields to return (default: ["acc", "description", "name", "taxonomy"])
- `limit` (optional): Maximum number of results (default: 100, max: 1000)
- `offset` (optional): Result offset for pagination (default: 0)
- `format` (optional): Response format - "json", "csv", "xml" (default: "json")

**Returns**:
```json
{
  "hits": [
    {
      "acc": "SAMN12345678",
      "description": "Sample description",
      "name": "Sample name",
      "taxonomy": "Taxonomic information"
    }
  ],
  "count": 42,
  "total": 150,
  "facets": {}
}
```

**Example Usage**:
```
search_samples(
    query="Mpox",
    fields=["acc", "description", "name"],
    limit=50,
    format="json"
)
```

**Error Responses**:
- 400: Invalid query or parameters
- 401: Authentication failed (for Webin services)
- 429: Rate limit exceeded
- 503: Service unavailable

---

### 2. search_studies

Search for ENA study/project records

**Signature**:
```
search_studies(
    query: str,
    fields: Optional[List[str]] = None,
    limit: int = 100,
    offset: int = 0,
    format: str = "json"
) -> Dict[str, Any]
```

**Parameters**:
- `query` (required): Search query string
- `fields` (optional): List of fields (default: ["acc", "description", "study_title", "author"])
- `limit` (optional): Maximum results (default: 100, max: 1000)
- `offset` (optional): Result offset (default: 0)
- `format` (optional): "json", "csv", "xml" (default: "json")

**Returns**:
```json
{
  "hits": [
    {
      "acc": "PRJNA12345678",
      "description": "Study description",
      "study_title": "Study Title",
      "author": "Author Name"
    }
  ],
  "count": 10,
  "total": 25
}
```

**Example Usage**:
```
search_studies(
    query="COVID-19",
    limit=50,
    format="csv"
)
```

---

### 3. search_runs

Search for ENA run (sequence) records

**Signature**:
```
search_runs(
    query: str,
    fields: Optional[List[str]] = None,
    limit: int = 100,
    offset: int = 0,
    format: str = "json"
) -> Dict[str, Any]
```

**Parameters**:
- `query` (required): Search query string
- `fields` (optional): List of fields (default: ["acc", "sample_accession", "experiment_accession", "instrument_platform"])
- `limit` (optional): Maximum results (default: 100, max: 1000)
- `offset` (optional): Result offset (default: 0)
- `format` (optional): "json", "csv", "xml" (default: "json")

**Returns**:
```json
{
  "hits": [
    {
      "acc": "SRR12345678",
      "sample_accession": "SAMN12345678",
      "experiment_accession": "SRX12345678",
      "instrument_platform": "ILLUMINA"
    }
  ],
  "count": 150,
  "total": 500
}
```

**Example Usage**:
```
search_runs(
    query="Mpox AND instrument_platform:ILLUMINA",
    fields=["acc", "sample_accession", "instrument_platform"],
    limit=200,
    format="json"
)
```

---

### 4. get_submission_details

Get detailed submission information

**Signature**:
```
get_submission_details(
    submission_id: str,
    format: str = "json"
) -> Dict[str, Any]
```

**Parameters**:
- `submission_id` (required): Submission accession or ID (e.g., "ERA12345678")
- `format` (optional): "json", "xml" (default: "json")

**Returns**:
```json
{
  "submission_id": "ERA12345678",
  "status": "public",
  "submission_date": "2023-06-15",
  "update_date": "2023-07-20",
  "studies": ["PRJNA12345678"],
  "samples": ["SAMN12345678", "SAMN12345679"],
  "runs": ["SRR12345678"],
  "files": [
    {
      "filename": "data.fastq",
      "size": 1024000,
      "checksum": "abc123"
    }
  ]
}
```

**Example Usage**:
```
get_submission_details(submission_id="ERA12345678")
```

---

### 5. download_data

Generate and return downloadable data reports

**Signature**:
```
download_data(
    query: str,
    report_type: str = "full",
    format: str = "csv"
) -> bytes
```

**Parameters**:
- `query` (required): Query to generate report for
- `report_type` (optional): "full", "condensed", "summary" (default: "full")
- `format` (optional): "csv", "excel", "json" (default: "csv")

**Returns**:
- Binary data of the generated report
- Includes metadata (query, date, filters used)

**Example Usage**:
```
download_data(
    query="Mpox AND country:USA",
    report_type="full",
    format="excel"
)
```

**Response Headers**:
```
Content-Type: application/vnd.ms-excel
Content-Disposition: attachment; filename=ena_report_20230615.xlsx
Content-Length: 2048000
```

---

## Common Query Syntax

### Boolean Operators
```
query1 AND query2       # Both conditions must be true
query1 OR query2        # Either condition must be true
NOT query               # Exclude results matching query
(query1 OR query2) AND query3  # Grouped conditions
```

### Field-Specific Queries
```
organism:"Homo sapiens"
country:USA
submission_date:[2023-01-01 TO 2023-12-31]
instrument_platform:ILLUMINA
study_accession:PRJNA123456
```

### Examples
```
# Search for all human samples from USA
organism:"Homo sapiens" AND country:USA

# Search for COVID-related studies from 2023
description:COVID-19 AND submission_date:[2023-01-01 TO 2023-12-31]

# Search for Illumina runs except from China
instrument_platform:ILLUMINA AND NOT country:China

# Search for recent Mpox samples
name:Mpox AND submission_date:[2023-01-01 TO *]
```

---

## Response Formats

### JSON Format
```json
{
  "hits": [ ... ],
  "count": 10,
  "total": 42,
  "offset": 0,
  "query": "Mpox"
}
```

### CSV Format
```
acc,description,name,taxonomy
SAMN123456,Sample 1,Name 1,Taxonomic info
SAMN123457,Sample 2,Name 2,Taxonomic info
```

### Excel Format
- Multiple sheets (one per data type)
- Formatted headers
- Auto-sized columns
- Built-in filters

---

## Error Handling

### Status Codes
```
200: Success
400: Bad Request (invalid parameters)
401: Unauthorized (authentication required)
403: Forbidden (access denied)
404: Not Found (resource not found)
429: Too Many Requests (rate limited)
500: Internal Server Error
503: Service Unavailable
```

### Error Response Format
```json
{
  "error": "Error message",
  "code": "ERROR_CODE",
  "details": {
    "parameter": "invalid_value",
    "reason": "Parameter must be between 1 and 1000"
  }
}
```

---

## Rate Limiting

- Limit: 100 requests per minute
- Backoff: Exponential backoff with retry
- Header: `X-RateLimit-Remaining` in response

---

## Authentication

### Required for
- Webin-REST services (authenticated submissions)
- User-specific data access

### Methods
1. **Environment Variables**:
   ```
   ENA_WEBIN_USERNAME=your_username
   ENA_WEBIN_PASSWORD=your_password
   ```

2. **Constructor Parameters**:
   ```python
   client = ENAClient(
       username="your_username",
       password="your_password"
   )
   ```

---

## Best Practices

1. **Validate Inputs**: Check accession numbers and query syntax before submitting
2. **Use Pagination**: Use limit and offset for large result sets
3. **Specify Fields**: Request only needed fields to reduce response size
4. **Handle Errors**: Implement proper error handling and retry logic
5. **Rate Limiting**: Respect rate limits and implement exponential backoff
6. **Caching**: Cache frequently used queries with appropriate TTL

---

## Examples

### Python
```python
from src.ena_api.client import ENAClient
from src.ena_api.sample import SampleAPI

client = ENAClient()
sample_api = SampleAPI(client)

# Search for Mpox samples
results = sample_api.search(
    query="Mpox",
    fields=["acc", "description", "name"],
    limit=100,
    format="json"
)

# Process results
for hit in results.get("hits", []):
    print(f"Accession: {hit['acc']}")
    print(f"Description: {hit['description']}")
```

### Natural Language
```
"Show me the latest Mpox samples from USA with their descriptions"
"Get submission details for study PRJNA12345678"
"Download COVID-19 sample data as Excel spreadsheet"
```

---

## Versioning

- API Version: 1.0.0
- Last Updated: 2026-03-16
- MCP Protocol Version: 0.8.0
