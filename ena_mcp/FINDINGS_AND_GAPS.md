# ENA MCP Server — Findings, API Quirks, and Proposal Gaps

**Date:** 2026-03-24
**Method:** Built a working FastMCP prototype, called real ENA APIs, captured responses

---

## 🔍 Real API Quirks Discovered (Use These in Your Proposal)

### 1. Browser API JSON Endpoint Returns 404
- **What happened:** `/ena/browser/api/json/PRJEB402` → 404 Not Found
- **But XML works:** `/ena/browser/api/xml/PRJEB402` → Full XML response
- **Impact on design:** Cannot use Browser API for JSON responses. Portal API is the
  real workhorse for structured JSON data.
- **Proposal fix:** Remove claims about "Browser API JSON" support. Be honest that
  Browser API only reliably returns XML, and explain why Portal API is primary.

### 2. EBI Search Domain Names Are NOT Intuitive
- **Wrong:** `ena-sample`, `ena-study` → returns "Invalid domain parameter"
- **Correct:** `sra-sample`, `sra-study`, `sra-experiment`, `sra-run`
- **Impact:** The proposal's pseudocode example (Section 4.4) may use wrong domain names.
  Need a domain resolution layer that maps user-friendly names.
- **Implemented:** `ENAClient.resolve_ebi_search_domain()` handles this mapping.

### 3. EBI Search Wraps ALL Field Values in Arrays
- **Raw response:** `{"acc": ["SAMEA118252051"], "name": [], "TAXON": ["10244"]}`
- **Expected:** `{"acc": "SAMEA118252051", "name": null, "TAXON": "10244"}`
- **Impact:** Without normalization, agents get confusing nested arrays for simple values.
  Empty arrays must become `null` (e.g., `"name": []` → `"name": null`).
- **This is the "normalizing heterogeneous responses" the project spec mentions.**

### 4. Portal API Returns 204 (Not 404) for No Results
- **Behavior:** When a search matches nothing, Portal returns HTTP 204 (No Content)
  with an empty body — NOT 404 or an empty JSON array.
- **Impact:** Must handle 204 specifically, otherwise JSON parsing will fail on empty body.

### 5. Portal API Requires Explicit Field Selection
- **Quirk:** If you don't specify `fields=`, Portal returns ONLY the accession column.
- **This is unintuitive.** Users expect all relevant fields by default.
- **Solution:** Each tool must define sensible default fields per result type.

### 6. Numeric Fields Come Back as Strings
- **Example:** `"read_count": "172787280"` (string, not integer)
- **Impact:** Agents doing comparisons or aggregations will get wrong results.
- **Decision needed:** Coerce known numeric fields to int/float? Or leave as strings
  and document? (Coercion is risky if field types change.)

### 7. Portal API Has 15 Result Types, Not Just 4-5
- `study, sample, read_run, read_experiment, analysis, assembly, taxon,
   analysis_study, read_study, coding, noncoding, sequence, tls_set, tsa_set, wgs_set`
- **Impact:** Proposal should scope which types to support in v1 and which are stretch goals.
- **Recommendation:** Core: study, sample, read_run, read_experiment. Stretch: analysis, assembly, taxon.

### 8. 102 Available Fields for Samples Alone
- The Portal API `/returnFields?result=sample` returns **102 columns**.
- This makes `list_ena_fields` tool essential — agents can't guess field names.
- **This is exactly the kind of "field discovery" tool the proposal should highlight.**

---

## 🔴 Critical Gaps in Current Proposal

### Gap 1: Proposal Claims FastMCP but Code Doesn't Use It
- **Proposal (Section 4.1):** "Built using Python's FastMCP framework"
- **Actual code (src/mcp_server/main.py):** Empty class with `register_tools()` placeholder.
  Uses `mcp==0.8.0` in requirements, not FastMCP.
- **Fix:** Replace with the working FastMCP server in `ena_mcp/server.py`.

### Gap 2: No Response Normalization Strategy
- **Project spec says:** "Normalizing heterogeneous ENA responses into consistent formats"
- **Proposal:** Mentions "Response Formatter Layer" but doesn't explain HOW normalization
  happens across APIs with different structures.
- **Reality:** Portal returns flat JSON objects. EBI Search wraps values in arrays.
  Browser returns XML. Each needs different normalization.
- **Fix:** Add specific examples of normalization in the proposal.

### Gap 3: Tool Composition Not Explained
- **Project spec says:** "Composing multiple ENA queries into a single logical operation"
- **Proposal:** Mentions "Composability" but only says "tools can be chained."
- **Fix:** Show `get_study_details` as a concrete example — one tool that chains
  study lookup → sample fetch → run fetch. Explain the design pattern.

### Gap 4: No Discussion of Portal API Field Discovery
- The Portal API has a `/returnFields` endpoint that lists all available fields per type.
- This is crucial for agent usability — agents need to know what's queryable.
- **Fix:** Add `list_ena_fields` tool to proposal and explain why it matters.

### Gap 5: Webin Authentication Still Completely Unknown
- Proposal mentions "internal authentication module" but:
  - No prototype of auth flow
  - No knowledge of whether it's JWT, Basic, or OAuth
  - Mentor hasn't responded to auth question
- **Fix:** Be transparent: "Auth module design will be finalized during Community Bonding
  once Webin credentials are available. Initial prototype supports credential injection
  via environment variables."

### Gap 6: Rate Limiting Strategy is Theoretical
- Proposal says "50 req/sec limit" and "TTL caching, exponential backoff"
- But: No actual implementation or measurement.
- **Reality:** Using httpx with asyncio.Semaphore(10) is sufficient for GSoC scope.
  True rate limiting can be added later.

### Gap 7: Chat UI is Premature Scope
- 2 weeks allocated (Weeks 8-9) for React frontend
- This time would be better spent on: more tools, better tests, documentation
- **The project spec says "Backend-Only (optional UI)"**

---

## ✅ Working Prototype Summary

### What's Built and Working:
1. **`ena_client.py`** — Async httpx client for Portal API, Browser API, EBI Search
2. **`server.py`** — FastMCP server with 5 registered tools:
   - `search_ena` — Structured Portal API search
   - `text_search_ena` — BM25 free-text search via EBI Search
   - `lookup_accession` — Auto-detect type from prefix, fetch record
   - `list_ena_fields` — Discover available fields per result type
   - `get_study_details` — Composed tool: study + samples + runs in one call
3. **24 passing tests** with real API response fixtures
4. **Live integration tests** confirmed against production ENA APIs

### Architecture Validated:
```
AI Agent → FastMCP (stdio/HTTP) → server.py → ena_client.py → ENA REST APIs
                                      ↓
                              Pydantic validation
                              Default field selection
                              EBI Search normalization
                              Error categorization
```

---

## 📋 Recommended Proposal Changes

1. **Replace pseudocode (Section 4.4)** with real working code from this prototype
2. **Add "API Quirks" subsection** to Section 4 showing you've tested real APIs
3. **Rewrite Section 4.2 table** to reflect actual API behaviors (Browser = XML only)
4. **Add `list_ena_fields` and `get_study_details`** to the tool list
5. **Reduce Chat UI scope** to 1 week or make it explicitly optional
6. **Add "field discovery" as a design principle** in Section 4.3
7. **Be specific about EBI Search domain mapping** — show the `sra-*` convention
8. **In Section 7 (Risks):** Add "API response inconsistencies" as a real risk you've encountered
