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

- Context:
- Options considered:
- Decision:
- Consequences and risk:
- Specification or acceptance criteria affected:
- Evidence that will verify it:

## Decision 3

- Context:
- Options considered:
- Decision:
- Consequences and risk:
- Specification or acceptance criteria affected:
- Evidence that will verify it:
