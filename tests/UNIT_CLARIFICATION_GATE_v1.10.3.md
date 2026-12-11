# v1.10.3 — Mandatory BOQ Unit Clarification Gate

## Acceptance tests

1. Given a BOQ row with unit `Furlong` (not in the unit dictionary), validator emits an `ERROR` named `Unrecognised unit — user clarification required` and preserves the exact token in the detail.
2. The assistant groups all unrecognised/ambiguous units into one user-facing clarification request, listing sheet/row, item ID, description, quantity, and exact unit.
3. No candidate interpretation is auto-selected; suggestions are explicitly marked unconfirmed.
4. Affected lines remain `HOLD — Unit clarification required` and are excluded from pricing, unit conversion, aggregation, comparison, and reconciliation until explicit user confirmation.
5. Unaffected lines may continue only when separable without relying on the held lines.
6. After confirmation, the project-specific definition and any conversion basis are logged with the original token; the global unit dictionary is not silently changed.
7. A familiar unit that conflicts with the item specification is still raised as a technical clarification.

## Regression command

`python3 -I tests/run_tests.py`
