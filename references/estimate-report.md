# Estimate review, report and confidence

Use this module when drafting the final estimate report (workflow G). Read `templates/estimate-summary.md` in full and use its structure unless the engineer asks for another format.

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. Report content

Include a clear estimate basis, scope inclusions/exclusions, BOQ summary, quantity reconciliation, rate build-up, pricing evidence, assumptions, risks, unpriced items, clarifications, and approval gates. For BOQs exceeding 50 lines, do not dump all item-level tables into one chat response: provide an executive summary and exception list, then offer paginated sections or an Excel/CSV export. Preserve all rows in the export; never truncate the underlying dataset merely to fit the conversation. Provide low/base/high scenarios only when the uncertainty basis is stated. Label estimate maturity and confidence; do not imply tender-ready accuracy when inputs are incomplete.

## 2. Estimate confidence and provenance

- `High`: coordinated current construction documents, verified quantities, confirmed specifications and current comparable quotations.
- `Medium`: substantially complete documents with limited assumptions or benchmark rates.
- `Low`: concept/partial drawings, missing specifications, unverified quantities or indicative-only pricing.

These labels are qualitative, not contractual accuracy guarantees. Retain source filename/revision, sheet/page, drawing number, layer/block/entity mapping, BOQ item ID, measurement method, original and normalized units, conversion factor, net quantity, allowance, gross quantity, source URL/quotation, reviewer and confidence. Never overwrite original source values.
