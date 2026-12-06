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

- Context:
- Options considered:
- Decision:
- Consequences and risk:
- Specification or acceptance criteria affected:
- Evidence that will verify it:
