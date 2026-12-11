# Testing Strategy

## Test layers
- **Unit tests:** parsers, geometry functions, unit conversions, validators, calculations, duplicate detection, and report formatting.
- **Integration tests:** DXF → extraction → measurement → BOQ reconciliation → workbook/report pipeline.
- **Regression tests:** one or more deterministic fixtures for every fixed defect.
- **Security tests:** malformed files, path traversal attempts, oversized inputs, unsafe content, and resource limits.
- **Acceptance tests:** representative end-to-end project cases with independently checked expected outputs.

## Required test categories
- Happy paths and negative/failure paths.
- Empty files, empty drawings, missing fields, invalid encodings, malformed DXF, unsupported entities, nested blocks, transforms, and ambiguous units.
- Duplicate and overlapping geometry, open/self-intersecting boundaries, zero-length segments, and invalid dimensions.
- Unit boundaries, conversion precision, extreme values, nulls, and incompatible units.
- BOQ duplicate candidates, legitimate repeated items, conflicting descriptions, unmatched items, and reconciliation variance.
- Report completeness, citations, assumption labels, and aggregation consistency.

## Test quality
- Use deterministic fixtures; tests must not depend on live network services or undocumented external state.
- Keep expected values independently derived and document tolerances.
- Do not weaken, skip, delete, or loosen tests solely to make a change pass.
- Test that original source files remain unchanged.
- Review generated workbook/report content, not just process exit codes.

## Execution and reporting
Record exact command, environment/runtime where relevant, test count, pass/fail/skip counts, and failure details. If tests were not run, state why. Never claim tests passed unless they actually executed and results were inspected.

## Definition of done
A bug fix includes a regression test. A pipeline change includes relevant integration coverage. High-risk parsing/calculation changes include edge cases and independent reasonableness checks.
