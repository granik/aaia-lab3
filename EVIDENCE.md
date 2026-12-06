# Verification evidence and acceptance decision

## Quality gate

| Command | Exit | Concise result |
| --- | ---: | --- |
| `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run ruff check .` | 0 | All checks passed. |
| `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run ruff format --check .` | 1 | `src/dependency_intelligence/service.py` would be reformatted; 31 other files are formatted. Left as-is because this verification task forbids code changes. |
| `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run mypy src tests checks` | 0 | Success: no issues found in 26 source files. |
| `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run pytest` | 0 | 15 passed. |

## Concurrency evidence

Command or test: `UV_CACHE_DIR=/tmp/dependency-intelligence-uv-cache uv run pytest -q tests/test_contract.py -m orchestration`; also `test_deps_dev_requests_start_concurrently`.

Observed timing/start-order evidence: `test_three_sources_start_concurrently` waits at a three-party gate and observes all three source starts before releasing any. `test_deps_dev_requests_start_concurrently` does the same with a two-party gate and observes both deps.dev calls started.

Why this proves overlap rather than only fast execution: the tests block each operation at the gate until every expected operation has arrived; elapsed time is not used as evidence.

## Cache evidence

Run the same API request twice, then inspect `GET http://127.0.0.1:8090/_admin/calls`.

First response cache state: `miss` for `fastapi==0.115.0`.

Second response cache state: `hit` for the same coordinate.

Upstream counters before/after the second request: before first request, counters were reset. After the first request: `{"pypi": 1, "osv": 1, "deps": 1, "deps_graph": 1}`. After the second request, counters were unchanged at `{"pypi": 1, "osv": 1, "deps": 1, "deps_graph": 1}`.

## Partial-failure evidence

Scan `unavailable-osv-demo==1.0.0` against the fixtures.

Successful fields retained: report status `partial`; `latest_version: "2.0.0"`, `licenses: ["MIT"]`, `direct_dependency_count: 1`.

Attributed failure: `service: "osv"`, `kind: "unavailable"`, `retryable: true`, `status_code: 503`; the fixture received two OSV calls because the HTTP policy retried once.

Why `vulnerabilities: null` is different from `vulnerabilities: []`: `null` means OSV did not return trustworthy data; `[]` means OSV succeeded and reported no advisories. The report therefore does not present this outage as a clean vulnerability result.

## Agent-tool boundary evidence

Attempt `../requirements.lock` through the tool adapter.

Observed result: `{"status": "invalid_manifest_path", "message": "hidden and parent path components are not allowed"}` for `../requirements.lock`; the scanner was not invoked.

Boundary being enforced: the tool rejects parent/hidden path components before reading a manifest or starting a scan, preventing traversal outside the trusted workspace root.

## Specification trace

| Acceptance criterion | Implementing commit(s) | Test or runtime evidence |
| --- | --- | --- |
| AC-01 | Supplied validation boundary (`domain.py`, `manifest.py`, `api.py`; initial commit `dd821ed`) | `tests/test_supplied.py::test_coordinate_and_manifest_validation`; scan request model validates coordinates before scanner invocation. |
| AC-02 | `3425452` T-01 PyPI, `2413a0f` T-02 OSV, `51bb972` T-03 deps.dev | `tests/test_contract.py::test_source_adapters_translate_valid_responses`; focused adapter checks also verified malformed schemas produce source-attributed `invalid_response`. |
| AC-03 | `51bb972` T-03 deps.dev, `40b4235` T-05 orchestration | Gate-based source and deps.dev concurrency tests observe every start before release. |
| AC-04 | `40b4235` T-05 orchestration | `tests/test_contract.py::test_package_limit_and_order_are_preserved`. |
| AC-05 | `ffe23b7` T-04 cache, `40b4235` T-05 orchestration | `tests/test_contract.py::test_cache_expires_and_evicts_lru` and `test_complete_result_is_cached_and_identical_misses_coalesce`; live API counters stayed unchanged on the second request. |
| AC-06 | `40b4235` T-05 orchestration | `test_partial_result_is_attributed_and_not_cached`; live `unavailable-osv-demo==1.0.0` scan returned partial metadata and supply-chain data with `vulnerabilities: null` and an attributed retryable OSV 503. |
| AC-07 | `40b4235` T-05 orchestration; supplied API transport | `tests/test_contract.py::test_api_maps_complete_and_failed_reports` verifies HTTP 503 and `failed` when every source fails. |
| AC-08 | `40b4235` T-05 orchestration; supplied API timeout boundary | `tests/test_contract.py::test_cancelling_final_waiter_cancels_sources` verifies cancellation propagation. A dedicated live/API total-deadline 504 check was not run. |
| AC-09 | Supplied agent boundary (`agent_tool.py`; initial commit `dd821ed`) | `tests/test_contract.py::test_agent_tool_rejects_parent_escape`; direct tool check returned `invalid_manifest_path` for `../requirements.lock` without scanning. |
| AC-10 | `3425452`, `2413a0f`, `51bb972`, `ffe23b7`, `40b4235` | Ruff lint, strict mypy, and all 15 tests pass. Ruff format check fails on `service.py`; documented readiness check passes. |

## Human acceptance decision

- Decision: accept with stated limitation
- Evidence supporting the decision: all 15 deterministic tests pass; Ruff lint and strict mypy pass; readiness passes; gate-based tests and live fixture/API checks demonstrate source overlap, cache reuse, partial failure attribution, and path rejection.
- Unresolved production risk: the full quality gate is not clean because Ruff reports `service.py` needs formatting. The API total-deadline 504 behavior was not independently exercised, and runtime checks used local deterministic fixtures rather than live upstream services.
- Why passing tests alone are or are not sufficient here: tests establish the covered contract behavior, while explicit fixture counters and responses provide runtime evidence for cache reuse and partial-source semantics. They do not establish production upstream availability or the untested total-deadline path.
