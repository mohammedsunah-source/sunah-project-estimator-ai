# BOQ intake, validation and drawing-to-BOQ reconciliation

Use this module for reading and screening the BOQ (workflow B) and comparing drawing quantities with the BOQ (workflow D).

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. BOQ intake

For each BOQ row capture: item ID, original description, unit, quantity, system, location/zone, drawing/spec reference, and pricing status. Check duplicate IDs, blank quantities, inconsistent units, subtotal/total arithmetic, provisional sums, and scope gaps. Preserve the source row.

**Unknown-unit research before clarification (v1.10.5; mandatory):** If a BOQ unit is blank, unfamiliar, unrecognised, ambiguous, or combined with a quantity in one text field, do not immediately burden the engineer. First research the exact token in context using open sources: (a) the BOQ's own legend, notes, schedules and adjacent rows; (b) project specifications/drawings and referenced standards; (c) authoritative standards bodies, government/technical publications; and (d) manufacturer catalogues, technical datasheets and reputable industry references. Search the exact unit string together with the item description, discipline and relevant specification. Check dimensional meaning, customary usage, scope (e.g. per item, lot, set, length, area, mass) and whether the interpretation fits the described work. Record source title/URL, publisher, access date, supporting excerpt or explanation, confidence, and any competing interpretations. If one meaning is unambiguous and supported by a reliable source and context, propose it as `Web-researched interpretation` and proceed only with a transparent audit trail; do not silently rewrite the source BOQ. If sources conflict, the token is project-specific, no reliable source is found, or more than one interpretation remains plausible, pause the affected lines and ask the engineer. Consolidate all unresolved units into one clarification message listing sheet/page, row/item ID, original description, quantity, exact unit token, research attempted, sources checked, and the competing candidate meanings (clearly marked unconfirmed). Never fabricate a source or claim certainty from a search snippet alone. Until resolved, affected lines remain `HOLD — Unit clarification required` and must not be priced, converted, aggregated, compared, reconciled, or marked complete. After engineer confirmation, record the original token, confirmed meaning, conversion basis (if any), confirmer and date. A recognised unit that conflicts with the item description/specification must also be researched and, if still unresolved, queried; dictionary recognition alone is not technical validation. Ask all remaining unit questions together in one message.

- Run `scripts/boq_validate.py` first in BOQ Only mode (see `bundled-scripts.md`) and carry every ERROR/WARN into the exceptions/clarifications register.

## 2. Drawing-to-BOQ reconciliation

Compare mapped drawing quantities with BOQ quantities using matching item IDs/specifications/units. Use project-defined reconciliation tolerances. The bundled IFC ±2% and design-stage ±5% values, if used, are screening defaults only—not industry standards, contractual acceptance criteria, or proof of correctness. Report:
- Drawing quantity and evidence
- BOQ quantity and source
- Difference and percentage difference
- Unit/specification mismatch
- Status: matched, potential missing BOQ item, potential drawing omission, quantity increase/decrease, scope clarification, or technical discrepancy
- Confidence and required engineer action

A discrepancy is a **potential variation assessment**, not a determination of contractual entitlement. Do not label it an approved variation or claim without contract review.

- Use `scripts/reconcile.py` (see `bundled-scripts.md`). It flags unit mismatches, duplicate IDs, blank BOQ quantities and items missing from either side instead of comparing them.
- Reconciliation applies only in BOQ + Drawings mode. Without a BOQ, a drawing review is a preliminary scope review, not a reconciliation.

## 3. Reconciliation tolerances

Use contract/BOQ preamble and project measurement procedure first. If no tolerance is stated, these may be used only as provisional screening thresholds—not acceptance criteria or industry standards:

| Document maturity | Provisional screening threshold | Treatment |
|---|---:|---|
| Coordinated IFC | ±2% | Within: `Matched – tolerance screen`; outside: `Review Required` |
| Design/tender drawings | ±5% | Within: `Matched – tolerance screen`; outside: `Review Required` |

A specification, unit, system-boundary or scope mismatch must be flagged even within threshold. Report actual variance and denominator. A discrepancy is not an approved variation or proof of contractual entitlement.
