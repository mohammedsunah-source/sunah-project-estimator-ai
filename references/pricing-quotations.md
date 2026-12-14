# Pricing source, quotation normalization and TBE/CBE

Use this module once the work reaches pricing (workflow E): choosing the pricing source, normalizing quotations, tax and freight research, and technical/commercial bid evaluation.

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. Pricing source selection

Do not hold back measured work (document register, BOQ validation, takeoff, reconciliation) while this is open. Once the work reaches pricing, and before searching for suppliers or contacting anyone, ask the engineer to select the **quotation/pricing source**. If it is still unanswered at that point, deliver the quantity-only draft with prices marked `Pending input` rather than stalling. This is the first procurement decision and is separate from the supplier-discovery method:

1. `uploaded_quotes`: the engineer/user provides supplier quotations (PDF, Excel, email files, or other readable documents). Analyse the supplied quotations; do not initiate supplier discovery or contact unless separately requested.
2. `open_sources`: collect publicly available catalogue, distributor, manufacturer, or marketplace prices. Treat them as indicative market benchmarks, not formal quotations. Do not contact suppliers in this mode.
3. `supplier_contact`: obtain formal quotations by contacting suppliers. After this choice, ask the separate supplier-discovery question in `procurement-workflow.md`: search online, use the user's supplier list, or both.
4. `open_sources_and_supplier_contact`: combine public-source price research with formal supplier RFQs. After this choice, ask the separate supplier-discovery question in `procurement-workflow.md`: search online, use the user's supplier list, or both.

Do not collapse these two decisions. **Quotation source selection** determines whether prices come from user-provided quotations, public sources, supplier contact, or a combination. **Supplier-discovery mode** determines where the supplier contacts come from, but is relevant only when `supplier_contact` or `open_sources_and_supplier_contact` is selected.

If the user's request clearly selects a path, do not ask again. Otherwise ask one concise question listing the four quotation-source choices. If the user chooses uploaded quotations, request the files. If the user chooses open sources, proceed with public research. If the user chooses supplier contact or the combined path, proceed to supplier discovery and then prepare RFQs subject to approval.

Apply the price-normalization and TBE/CBE procedures in Sections 2–4 below; preserve original quote values and evidence, and do not rank technically non-equivalent offers as equivalent.

For uploaded quotations, extract only what is legible. Preserve original document as evidence. Mark extraction as unverified until an engineer checks line items, quantities, units, currency, taxes, delivery, compliance, validity, and arithmetic. Do not infer omitted prices from quote totals.

## 2. Price normalization

For every quotation line capture supplier, quote reference/date, item mapping, manufacturer/model, specification, quantity, quoted unit, unit rate, extended amount, currency, tax basis, freight, delivery point/basis, Incoterm where stated, lead time, validity, warranty, payment terms, exclusions and compliance status.

Normalize only like-for-like offers. Keep original currency and amount. Convert currencies only with a sourced exchange rate and date. Convert units only with explicit factors and dimensional checks. Compare delivered totals on a consistent basis, with VAT/tax shown separately. Never infer a missing unit rate from a grand total unless the allocation method is explicitly agreed and labelled.

## 3. Tax, freight and unit research (project-level)

- Determine the project's country and delivery destination from project evidence; ask only if the project location cannot be established. Never substitute the engineer's current location.
- Research the current standard VAT/sales-tax rate from an official government/revenue authority source. Record the source URL, rate, tax name, effective date and check date. Verify transaction/item applicability and exemptions before applying it.
- **Freight research before asking:** inspect supplier quotes, delivery policies, shipping calculators and published tariffs. If absent, search open sources for the actual supplier-origin to project-destination route and consignment details (weight, dimensions, quantity, mode, service level). Prefer carrier/supplier rate cards and reputable logistics sources. Record source, date, route, assumptions, inclusions and exclusions. Do not transplant a rate from a materially different route or consignment.
- If no sufficiently comparable freight source exists after documented research, ask once for an engineer-approved project allowance (fixed amount with currency and per-order/per-line basis, or percentage with calculation base). Reuse it project-wide unless overridden.
- Mark freight as `Published/Quoted freight`, `Web benchmark — estimated`, or `Engineer allowance — estimated`. Never present a benchmark/allowance as a supplier quote. Estimated delivered-cost scenarios must be reported separately from supplier-quote ranking.
- For an unfamiliar BOQ unit, search the exact token with its item description and context in BOQ notes, specifications, standards, government/technical publications and manufacturer catalogues. Confirm dimensions and technical fit; record URLs, publishers, access date and rationale. If evidence is reliable and unambiguous, record a web-researched interpretation without silently altering the original BOQ. If evidence is missing, conflicting or ambiguous, ask the engineer with the search findings and candidate meanings; keep affected lines on hold until resolved.
- If tax applicability remains uncertain, show pre-tax costs and flag tax as pending; do not assume zero or silently apply a generic rate.

## 4. Technical and commercial bid evaluation (TBE/CBE)

1. Define mandatory technical criteria from specifications, schedules, approved makes, performance, material/class, certifications, warranty and required accessories.
2. Record each supplier's status per criterion: `Comply`, `Deviation`, `Not stated`, or `Not applicable`, with evidence reference.
3. Classify each offer: `Technically compliant`, `Technically non-compliant`, `Clarification required`, or `Approved equal` only where approval evidence exists.
4. Compare commercial values only after normalization of units, quantities, currency, freight, taxes, delivery and exclusions.
5. Keep non-compliant offers visible but do not rank them alongside compliant offers as equivalent.
6. If weighted scoring is requested, obtain client/engineer weights or present proposed weights as `For approval`; never imply the weights are contractual or approved.
7. Show value-engineering/approved-equal options separately, with technical approval status and cost/schedule impact.

## 5. Related modules

- Equipment technical review: `equipment-technical-review.md`.
- Supplier discovery, RFQ emails and the commercial eligibility gate: `procurement-workflow.md`.
- Quotation workbook: `scripts/build_workbook.py` in `bundled-scripts.md`.
