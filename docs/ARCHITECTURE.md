# Architecture - ENA REST MCP Server

## Overview

The ENA REST MCP Server is a Model Context Protocol implementation that exposes European Nucleotide Archive (ENA) REST services to AI agents in a safe, structured, and reproducible way.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     AI Agent / LLM Client                       │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           │ MCP Protocol
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│              MCP Server (FastMCP Framework)                     │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │            Tool Registry & Request Handler                │  │
│  │  - search_samples                                         │  │
│  │  - search_studies                                         │  │
│  │  - search_runs                                            │  │
│  │  - get_submission_details                                 │  │
│  │  - download_data                                          │  │
│  └──────────┬────────────────────────────────────────────────┘  │
└─────────────▼──────────────────────────────────────────────────┘
              │
              │
┌─────────────▼──────────────────────────────────────────────────┐
│              ENA API Client Layer                               │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐      │
│  │ SampleAPI    │  │ StudyAPI     │  │ RunAPI          │      │
│  │ Client       │  │ Client       │  │ Client          │      │
│  └──────────┬───┘  └──────┬───────┘  └────────┬────────┘      │
│             │             │                   │                 │
│             └─────────────┼───────────────────┘                 │
│                           │                                     │
│                      ┌────▼────┐                                │
│                      │ENAClient │                               │
│                      │(BaseHTTP)│                               │
│                      └────┬─────┘                               │
└──────────────────────────┼──────────────────────────────────────┘
                           │
                           │ HTTP/REST
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                 ENA REST API Services                           │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐  │
│  │ EBI Search       │  │ Webin-Report     │  │ ENA Browser  │  │
│  │ (Public)         │  │ (Authenticated)  │  │ (Public)     │  │
│  └──────────────────┘  └──────────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. MCP Server (`src/mcp_server/`)

**Responsibility**: Implement the MCP protocol and define tools available to AI agents

**Key Components**:
- `main.py`: MCPServer class
  - Tool registration
  - Request handling
  - Response formatting
  - Error handling

**Tools Exposed**:
```
search_samples(query, fields, limit, format)
  - Search for sample records

search_studies(query, fields, limit, format)
  - Search for study metadata

search_runs(query, fields, limit, format)
  - Search for run/experiment records

get_submission_details(study_id)
  - Retrieve submission information

download_data(query, format)
  - Generate downloadable reports
```

### 2. ENA API Client (`src/ena_api/`)

**Responsibility**: Provide Python interfaces to ENA REST APIs

**Structure**:
```
ena_api/
├── client.py          # Base HTTP client for ENA APIs
├── sample.py          # SampleAPI - sample queries
├── study.py           # StudyAPI - study queries
└── run.py             # RunAPI - run/experiment queries
```

**Key Features**:
- HTTP session management with retry strategy
- Authentication support (Webin credentials)
- Multiple data format support (JSON, XML, CSV)
- Timeout and error handling

### 3. Utilities (`src/utils/`)

**Responsibility**: Provide utility functions for data processing and validation

**Modules**:
- `formatters.py`: Convert data to different formats (JSON, CSV, Excel)
- `validators.py`: Validate accessions, queries, and input parameters
- `logger.py`: Centralized logging configuration

## Data Flow

### Sample Search Query Flow

```
1. AI Agent sends MCP request
   └─> {"tool": "search_samples", "params": {"query": "Mpox", "limit": 100}}

2. MCP Server receives and parses request
   └─> Validates input using validators.validate_query()

3. MCP Server routes to SampleAPI
   └─> SampleAPI.search(query="Mpox", limit=100)

4. SampleAPI calls ENAClient
   └─> ENAClient.search(query="Mpox", service="sample", limit=100)

5. ENAClient makes HTTP request to EBI Search
   └─> GET https://www.ebi.ac.uk/ebisearch/ws/rest/sra-sample?query=Mpox...

6. EBI Search returns JSON response
   └─> HTTP 200 OK with results

7. ENAClient parses response and returns
   └─> Dict[str, Any] with results

8. SampleAPI returns formatted results
   └─> SampleAPI response

9. MCP Server formats response
   └─> Formats as JSON/CSV/Excel based on request

10. Response sent to AI Agent
    └─> Summary + Links to raw data
```

## Authentication Flow

```
Webin-REST (Authenticated Services)
├─> Credentials provided via .env or constructor
├─> Credentials cached in session.auth
├─> Automatically included in HTTP requests
└─> Handles 401 errors and re-authentication

EBI Search (Public)
├─> No authentication required
├─> Rate limiting handled by retry strategy
└─> Graceful degradation on service unavailability
```

## Error Handling Strategy

```
Request Failure
├─> HTTP Status Errors (4xx, 5xx)
│   ├─> Log error details
│   ├─> Retry with backoff (configurable)
│   └─> Return error to agent
├─> Network Errors
│   ├─> Timeout after configured duration
│   ├─> Retry with exponential backoff
│   └─> Return error to agent
└─> Validation Errors
    ├─> Validate inputs before request
    ├─> Return validation error immediately
    └─> No API call made
```

## Performance Considerations

### 1. Caching
- Query results cached for TTL (configurable)
- Reduces redundant API calls
- Configurable via environment variables

### 2. Connection Pooling
- HTTP sessions reuse connections
- Reduces connection overhead
- Automatic cleanup via context managers

### 3. Result Pagination
- Support for limit/offset pagination
- Configurable max limit (default: 1000)
- Prevents memory overload

### 4. Async Support (Future)
- Plan to add async/await support
- Allow concurrent requests
- Improve response time for multiple queries

## Security Considerations

### 1. Input Validation
- Accession number format validation
- Query string validation (length, characters)
- SQL injection prevention
- Command injection prevention

### 2. Credential Management
- Credentials stored in .env file (not in code)
- Environment variable loading via python-dotenv
- No credentials logged or exposed
- Support for Webin authentication

### 3. Rate Limiting
- Configurable request timeout
- Automatic retry with backoff
- Respect API rate limits
- Graceful error handling

### 4. HTTPS/SSL
- All ENA API calls use HTTPS
- Certificate verification enabled
- Secure data transmission

## Testing Strategy

### Unit Tests
- Test each API client method independently
- Mock HTTP responses
- Test validation functions
- Test data formatters

### Integration Tests
- Test end-to-end workflows
- Use test ENA accounts (if available)
- Verify response formats
- Test error scenarios

### Performance Tests
- Measure response times
- Track memory usage
- Test with large datasets
- Verify pagination

## Deployment Considerations

### Docker Support (Future)
- Dockerfile for containerization
- docker-compose for local development
- Environment configuration via docker env

### Cloud Deployment (Future)
- Kubernetes deployment manifest
- Horizontal scaling support
- Load balancing configuration

## Configuration Management

### Environment Variables
```
.env file contains:
- ENA_WEBIN_USERNAME: Webin credentials
- ENA_WEBIN_PASSWORD: Webin credentials
- MCP_SERVER_HOST: Server host
- MCP_SERVER_PORT: Server port
- LOG_LEVEL: Logging level
- CACHE_ENABLED: Enable caching
- CACHE_TTL: Cache time-to-live
```

### Config Files
```
config/ directory contains:
- server_config.yaml: Server configuration
- api_config.yaml: API endpoints and settings
```

## Future Enhancements

1. **Async/Await Support**: Improve performance for concurrent requests
2. **Caching Layer**: Redis integration for distributed caching
3. **Webin-REST Integration**: Support authenticated submission API
4. **WebUI Frontend**: Simple web interface for testing
5. **Analytics**: Query analytics and usage tracking
6. **Complex32 Data Type Support**: Handle complex genomic data
7. **Batch Operations**: Support bulk queries and submissions
