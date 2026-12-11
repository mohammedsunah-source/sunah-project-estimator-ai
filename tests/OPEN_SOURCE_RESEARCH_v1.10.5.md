# v1.10.5 — Open-source-first freight and unit research acceptance tests

1. When a BOQ unit is unfamiliar, search the exact token with the item description and discipline before asking the engineer.
2. Inspect project notes/legends/specifications and authoritative technical/standards sources before relying on general web results.
3. Record each source URL, publisher, access date, evidence and interpretation; do not rely on a search snippet alone.
4. If one meaning is reliably and unambiguously supported, label it `Web-researched interpretation` and preserve the original BOQ token; do not silently rewrite source data.
5. If no reliable source exists, sources conflict, or multiple meanings remain plausible, ask the engineer in a consolidated query and hold only affected lines.
6. For freight, inspect supplier quotation, supplier delivery policy/calculator and published rate cards first.
7. If no supplier freight is stated, search public carrier/logistics sources for the actual origin-to-project route and matching consignment details (weight, dimensions, quantity, mode and service level).
8. Do not reuse freight prices from materially different routes/consignments; record inclusions/exclusions, date, source and assumptions.
9. If no comparable freight evidence exists, then ask once for a project-level engineer allowance; do not ask before attempting open-source research.
10. Distinguish `Published/Quoted freight`, `Web benchmark — estimated`, and `Engineer allowance — estimated` in the estimate.
11. A public freight benchmark or engineer allowance may support an estimated delivered-cost scenario but must never be misrepresented as a supplier quote or used to declare `LOWEST supplier quote`.
12. Batch all unresolved questions; never convert missing freight/tax to zero.

## Validation boundary

These are conversational workflow acceptance criteria. The bundled Python workbook/validator scripts do not themselves perform web searches; the assistant must use available web-search capability at runtime. Passing the existing script tests does not prove that live web research was executed.


## v1.10.6 workbook enforcement

The workbook requires `freight_basis`, `freight_source`, `freight_date`, `freight_publisher`, and `freight_scope` for supplier-quote eligibility. Only `Supplier quoted` qualifies for supplier quote ranking. `Carrier published`, `Web benchmark estimate`, and `Engineer allowance estimate` are shown in a separate estimated-delivered-cost formula and are excluded from `LOWEST`. Tax eligibility requires `tax_basis`, `tax_source`, `tax_date`, `tax_publisher`, and `tax_applicability`. The `Assumptions & Evidence` sheet stores the evidence metadata.
