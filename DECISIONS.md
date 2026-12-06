# Engineering decisions

Record only decisions that affect behavior, interfaces, failure semantics, or
verification. “The AI suggested it” is not a rationale.

## Decision 1

- **Context:** The PyPI adapter was a TODO. SPEC point 4.1 requires fetching metadata by normalized package name and returning the latest exact version and optional "requires_python".
- **Options considered:** implement schema validation in the adapter itself OR use the existing PyPIResponse DTO and parse_response helper.
- **Decision:** Use the existing schema and parser.
- **Consequences and risk:** Schema failures are raised as source-attributed invalid_response errors. The public adapter contract test remains blocked by the unimplemented OSV adapter, test fails.
- **Specification or acceptance criteria affected:** SPEC points 4.1 and AC-02 for PyPI metadata and malformed-response handling.
- **Evidence that will verify it:** Ruff check passed. A focused inline check confirmed metadata mapping and PyPI-attributed invalid_response for an invalid version. pytest -q tests/test_contract.py::test_source_adapters_translate_valid_responses was run and failed at OSV with NotImplementedError. Only pypi.py was changed.

## Decision 2

- **Context:** The OSV adapter was a TODO. SPEC point 4.2 requires a successful empty result when `vulns` is omitted, and deterministic merging of advisories connected by alias.
- **Options considered:** Add response parsing and alias merging directly to the adapter OR reuse the existing OSV response model, parser and advisory merger.
- **Decision:** Reused the existing schema and merger. The adapter now posts the exact PyPI coordinate to `/v1/query`, converts validated entries to domain advisories and returns them merged.
- **Consequences and risk:** The full public source-adapter contract test also exercises the still-unimplemented deps.dev adapter.
- **Specification or acceptance criteria affected:** SPEC point 4.2 and criterion AC-02 for OSV results and malformed responses.
- **Evidence that will verify it:** Ruff check and the transitive-alias test passed. Focused inline checks passed for omitted vulns, merged aliases and representative, summary retention, and attributed schema failure. Only osv.py file changed.

## Decision 3

- **Context:** The deps.dev adapter was a TODO. The contract requires concurrent metadata and graph requests and validated supply-chain data.
- **Options considered:** Perform the endpoint calls sequentially or concurrently; validate response structures locally or use the provided deps.dev schemas.
- **Decision:** Used `asyncio.gather` to overlap both GET requests and the existing schema parser to validate the responses. The adapter returns licenses, publication time, and the count of DIRECT graph nodes. URL path components are encoded.
- **Consequences and risk:** Invalid or incomplete schemas raise deps.dev-attributed `invalid_response` errors. Missing repeated metadata fields default to empty values; the graph still requires a valid SELF root. If one endpoint fails, `gather` raises while its sibling request may continue until it finishes or is cancelled by its caller.
- **Specification or acceptance criteria affected:** SPEC points 4.3, AC-02 and AC-03; concurrent requests, supply-chain fields, graph root/error validation, and handling of absent repeated fields
- **Evidence that will verify it:** Both `test_deps_dev_requests_start_concurrently` and `test_source_adapters_translate_valid_responses` passed. Focused checks passed for empty optional fields and rejection of missing structure, invalid roots, duplicate roots, graph errors, and node errors. Only deps_dev.py file was changed.

## Decision 4

- **Context:** The cache methods were unimplemented. The contract requires concurrency-safe TTL expiry, LRU eviction, and live-entry counts.
- **Options considered:** Store entries in a plain dictionary and track recency separately, or use an ordered mapping for LRU order.
- **Decision:** Implemented an `OrderedDict` guarded by an `asyncio.Lock`. Entries expire based on monotonic-clock timestamps set at insertion. Reads move live entries to most-recently-used position without refreshing expiry. Inserts evict the least recently used entry when capacity is exceeded; `size()` removes expired entries before counting.
- **Consequences and risk:** Non-finite or non-positive TTLs and non-positive capacities are rejected. Expiry cleanup scans stored entries, so cleanup cost grows linearly with cache capacity.
- **Specification or acceptance criteria affected:** Cache TTL, insertion-fixed expiry, LRU eviction, concurrency safety, and live `size()` behavior.
- **Evidence that will verify it:** `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run pytest -q tests/test_contract.py::test_cache_expires_and_evicts_lru` passed. Ruff check passed. Only `cache.py` file was changed.

## Decision 5

- **Context:** The scanner’s scan and assess methods were unimplemented. The contract requires bounded, ordered package scans; concurrent source calls; complete-only caching; and coalesced requests.
- **Options considered:** Run packages or sources sequentially OR use async tasks with concurrency limits and per-coordinate single-flight sharing.
- **Decision:** Added a semaphore for package concurrency and gather-based tasks for stable result order and concurrent source calls. Added cache hit/miss handling and single-flight coalescing. Source failures are captured individually so successful sources still contribute partial assessments; only complete assessments are cached. Cancellation cleans up pending package and source tasks.
- **Consequences and risks:** Unexpected source exceptions become safe, non-retryable unexpected failures attributed to that source. Cancellation behavior is covered by the focused orchestration tests; broader load and race scenarios are not covered by this focused run.
- **Specification or acceptance criteria affected:** Source concurrency, package limits and order, cache policy and status, partial results, and single-flight cancellation behavior.
- **Evidence that will verify it:** `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run pytest -q tests/test_contract.py -m orchestration` passed (5 tests). Ruff and mypy checks on service.py passed. Only service.py was changed.
