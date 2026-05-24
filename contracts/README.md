# Alexandria Contracts

Status: draft v1 contract fixtures for the Python v0 hardening path.

These contracts describe the pre-frontend API surfaces implemented by the Python harness. They intentionally wrap the current behavior instead of requiring a Rust/Go rewrite.

Source design/provenance:

- Stack gate: `IMPLEMENTATION_SPEC.md`, `plan-v2.md`.
- Current harness schema/API: `src/alexandria_harness/db.py`, `src/alexandria_harness/server.py`.
- Quality/feedback design: `docs/admission-quality-spec.md`, `docs/quality-slider-stress-test.md`.

Schemas in `jsonschema/` are intentionally permissive where the current Alexandria core contract is still evolving.
