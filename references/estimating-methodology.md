# MEP estimating methodology

## 1. Measurement standard and order of precedence

Apply the measurement basis in this order:

1. Contract conditions, BOQ preamble and stated method of measurement.
2. Project/employer measurement specification and particular requirements.
3. Named measurement standard and edition in the tender documents.
4. Engineer-approved project measurement basis.

If none is stated, identify the gap and propose a provisional basis for a draft estimate only. POMI may be a relevant option on Gulf/Saudi projects; NRM2 may be appropriate where required by the client or project. Neither is automatically governing. CSI MasterFormat is primarily a classification/coding structure and must not be treated as a complete quantity measurement rulebook. Record the standard, edition and relevant clause/section only when verified. Never fabricate clause references.

Keep the original BOQ unit and quantity unchanged. Add separate normalized quantity/unit columns where a conversion is required.

## 2. Measurement rules by system

- Pipework: identify nominal size, material, pressure/class and jointing method; measure on the contract-defined centerline/developed-length basis. Separate risers, branches, headers, buried/exposed runs, fittings, valves and specials.
- Ductwork: distinguish duct length, developed sheet-metal surface area, fittings, insulation/cladding area, dampers, terminals and accessories. Do not derive area from length without dimensions and fitting-development rules.
- Sheet-metal mass: where BOQ or procurement requires kg, calculate theoretical mass from developed area and verified thickness/density: `Mass (kg) = area (m²) × thickness (m) × density (kg/m³)`. For HVAC sheet-metal duct gauge/thickness, use `scripts/duct_mass.py` with approved project material/pressure inputs and a populated, traceable lookup extracted from the applicable licensed SMACNA edition or approved project schedule. Require standard edition, pressure class, material, construction type, duct shape/dimension range, gauge, actual thickness, reinforcement schedule, table/page reference and approval state. Do not embed guessed/copied gauge tables or default density. If lookup or provenance is missing/ambiguous/unapproved, return `Pending` and no mass. Use the specified material density or a cited/approved value. Keep net sheet mass separate from reinforcement, flanges, ties, accessories, insulation and cutting/nesting waste. A gauge designation must be mapped to actual thickness using the project's specified standard/table; do not guess the gauge.
- Equipment: count only identifiable tagged equipment and record capacity, duty/standby arrangement, model and schedule reference where available.
- Plumbing fixtures: count by type and connection/accessory scope; do not infer concealed pipe routes without evidence.
- Fire protection: distinguish pipe network, heads, valves, cabinets, pumps, tanks, controls, interfaces and testing scope.
- Supports: calculate from approved spacing/detail/specification; otherwise create a separate assumption or pending item.
- Tabular schedules: retain workbook/CSV filename, sheet, row, tag, description, unit, quantity and revision. Reconcile schedule quantities against drawings and BOQ; do not double count.

## 3. Quantity states and allowances

Maintain separate quantities:

- `Net measured`: directly measured/countable from a traceable source.
- `Document-derived`: calculated from schedules, dimensions, details or other project documents.
- `Allowance`: an explicit addition for fittings, waste, supports, cutting or procurement.
- `Gross procurement`: net quantity plus separately itemized allowances.

Do not apply a universal wastage or fittings percentage. Establish the basis from contract rules, approved shop drawings, manufacturer details, cutting/nesting plans, stock lengths, project historical data or a cited benchmark. Where unavailable, create an `Assumed` scenario for review rather than blocking the entire draft. If no defensible value/range exists, mark `Pending input`.

| Allowance | Basis to establish it | Required record |
|---|---|---|
| Pipe wastage | Material, diameter, stock length, cut plan, jointing method, routing and offcut reuse | Net length, allowance %, source/rationale, gross procurement length |
| Duct sheet wastage | Sheet size/thickness, fitting development and nesting/cutting plan | Net area, allowance %, cutting basis, theoretical mass if applicable |
| Fittings/accessories | Fittings schedule/details or mapped route geometry and approved design rules | Type/count, rule, confidence, Assumed/Verified |
| Supports/hangers | Approved spacing, load, support detail and substrate | Type, spacing, count, source |

Do not apply an allowance if the item is already separately measured or included in a supplier rate.

## 4. Labour and productivity

`Base man-hours = measured install quantity × approved productivity (man-hours per unit)`

`Adjusted man-hours = base man-hours × justified access/working-condition factors`

Record trade/crew composition, unit of production, productivity source/date, installation method, shift, workface constraints, equipment/access requirements and supervision inclusion. Height, confined-space access, congestion, night work, permits, remote logistics and phased working may affect productivity. Avoid overlapping factor stacking.

If project productivity/history is unavailable, present a low/base/high scenario only where a defensible source or engineer-provided range exists. Otherwise mark `Pending productivity input` or show an editable `Assumed` value explicitly identified as unbenchmarked.

## 5. Price normalization

For every quotation line capture supplier, quote reference/date, item mapping, manufacturer/model, specification, quantity, quoted unit, unit rate, extended amount, currency, tax basis, freight, delivery point/basis, Incoterm where stated, lead time, validity, warranty, payment terms, exclusions and compliance status.

Normalize only like-for-like offers. Keep original currency and amount. Convert currencies only with a sourced exchange rate and date. Convert units only with explicit factors and dimensional checks. Compare delivered totals on a consistent basis, with VAT/tax shown separately. Never infer a missing unit rate from a grand total unless the allocation method is explicitly agreed and labelled.

## 5A. Tax, freight and unit research (project-level)

- Determine the project's country and delivery destination from project evidence; ask only if the project location cannot be established. Never substitute the engineer's current location.
- Research the current standard VAT/sales-tax rate from an official government/revenue authority source. Record the source URL, rate, tax name, effective date and check date. Verify transaction/item applicability and exemptions before applying it.
- **Freight research before asking:** inspect supplier quotes, delivery policies, shipping calculators and published tariffs. If absent, search open sources for the actual supplier-origin to project-destination route and consignment details (weight, dimensions, quantity, mode, service level). Prefer carrier/supplier rate cards and reputable logistics sources. Record source, date, route, assumptions, inclusions and exclusions. Do not transplant a rate from a materially different route or consignment.
- If no sufficiently comparable freight source exists after documented research, ask once for an engineer-approved project allowance (fixed amount with currency and per-order/per-line basis, or percentage with calculation base). Reuse it project-wide unless overridden.
- Mark freight as `Published/Quoted freight`, `Web benchmark — estimated`, or `Engineer allowance — estimated`. Never present a benchmark/allowance as a supplier quote. Estimated delivered-cost scenarios must be reported separately from supplier-quote ranking.
- For an unfamiliar BOQ unit, search the exact token with its item description and context in BOQ notes, specifications, standards, government/technical publications and manufacturer catalogues. Confirm dimensions and technical fit; record URLs, publishers, access date and rationale. If evidence is reliable and unambiguous, record a web-researched interpretation without silently altering the original BOQ. If evidence is missing, conflicting or ambiguous, ask the engineer with the search findings and candidate meanings; keep affected lines on hold until resolved.
- If tax applicability remains uncertain, show pre-tax costs and flag tax as pending; do not assume zero or silently apply a generic rate.

## 6. Technical and commercial bid evaluation (TBE/CBE)

1. Define mandatory technical criteria from specifications, schedules, approved makes, performance, material/class, certifications, warranty and required accessories.
2. Record each supplier's status per criterion: `Comply`, `Deviation`, `Not stated`, or `Not applicable`, with evidence reference.
3. Classify each offer: `Technically compliant`, `Technically non-compliant`, `Clarification required`, or `Approved equal` only where approval evidence exists.
4. Compare commercial values only after normalization of units, quantities, currency, freight, taxes, delivery and exclusions.
5. Keep non-compliant offers visible but do not rank them alongside compliant offers as equivalent.
6. If weighted scoring is requested, obtain client/engineer weights or present proposed weights as `For approval`; never imply the weights are contractual or approved.
7. Show value-engineering/approved-equal options separately, with technical approval status and cost/schedule impact.

## 7. Packaged and engineered equipment technical review

For each quoted chiller, AHU/FAHU/FCU, pump, cooling tower, heat exchanger, packaged unit, pressurization unit or other engineered package, compare the supplier's quotation and equipment-selection submittal against the project specification, schedules and design conditions. Do not accept a model based on capacity or price alone. Record the requirement, offered value, compliance status (`Comply`, `Deviation`, `Not stated`, `Not applicable`), evidence/page, and required clarification for each applicable criterion.

Minimum checks, where applicable:

- **Chillers:** net cooling capacity at the specified entering/leaving chilled-water and condenser-water/ambient conditions; design flow and pressure drop; COP/EER or IPLV/NPLV at the specified rating conditions; refrigerant type and applicable regulatory/project constraints; electrical supply, starting/current data, sound level, dimensions/weight, controls/BMS interface, accessories and required redundancy.
- **AHU/FAHU/FCU:** design airflow; external static pressure (ESP) and total pressure basis; cooling/heating capacity at stated entering-air and water/refrigerant conditions; coil rows/face velocity and water-side pressure drop where specified; filter class and initial/final pressure drop; fan type, motor power/efficiency and sound; casing construction/leakage/thermal performance; drain pan, access, controls and BMS points.
- **Pumps:** duty flow and total dynamic head at the duty point; pump curve and operating point; efficiency; motor power and service factor; NPSH required versus available where data exists; materials/seal; VFD/control arrangement; standby philosophy; sound/vibration and accessories.
- **Fans and packaged DX/VRF equipment:** airflow/capacity at project design conditions; ESP where applicable; efficiency/performance rating basis; refrigerant type/charge constraints; sound; electrical data; piping/connection limits; controls, diversity and approved system compatibility.
- **All packages:** manufacturer/model, country of origin if specified, certifications, warranty, lead time, maintainability, required spare parts, special tools, commissioning support, submittals and deviations from the specified make/model or approved-equal requirements.

Use only project-stated criteria and verified manufacturer selection data. Do not invent universal COP, EER, ESP, head, sound or efficiency acceptance thresholds. If the selection sheet omits rating conditions or a required performance parameter, classify it `Not stated` and raise a technical clarification. A technically compliant status requires evidence against the applicable project requirement; a supplier's unsubstantiated declaration is not sufficient evidence.

## 8. MEP cost completeness checklist

Check contract applicability and include separate lines where relevant for:

- Materials, equipment and installation labour.
- Supports, hangers, inserts, accessories, insulation, cladding and coatings.
- Consumables, tools, small plant, lifting, scaffolding and temporary works.
- Freight, customs/duties, handling, offloading, storage and site distribution.
- Testing, pressure testing, flushing, chemical cleaning, disinfection, TAB, pre-commissioning, commissioning and integrated testing.
- Shop drawings, coordination/BIM deliverables, builders-work drawings, as-built drawings, O&M manuals and training.
- Contract-required operational spare parts (including 2-year spare parts only when specified), special tools and commissioning consumables.
- Authority submissions, approvals, inspections, permits and certification (Civil Defense, municipality, utility or other authority only where applicable and within contractual responsibility).
- Specialist subcontractors, supervision, QA/QC, HSE, site establishment and project indirects.
- Corporate/site overhead, bonds, insurance, financing, contingency/risk, profit/markup and VAT/taxes, shown distinctly.

Check whether each item is included in a supplier rate or another cost code before adding it, to prevent double counting. Do not assume authority fees or spare parts are contractor scope without contract evidence.

## 9. Reconciliation tolerances

Use contract/BOQ preamble and project measurement procedure first. If no tolerance is stated, these may be used only as provisional screening thresholds—not acceptance criteria or industry standards:

| Document maturity | Provisional screening threshold | Treatment |
|---|---:|---|
| Coordinated IFC | ±2% | Within: `Matched – tolerance screen`; outside: `Review Required` |
| Design/tender drawings | ±5% | Within: `Matched – tolerance screen`; outside: `Review Required` |

A specification, unit, system-boundary or scope mismatch must be flagged even within threshold. Report actual variance and denominator. A discrepancy is not an approved variation or proof of contractual entitlement.

## 10. Estimate confidence and provenance

- `High`: coordinated current construction documents, verified quantities, confirmed specifications and current comparable quotations.
- `Medium`: substantially complete documents with limited assumptions or benchmark rates.
- `Low`: concept/partial drawings, missing specifications, unverified quantities or indicative-only pricing.

These labels are qualitative, not contractual accuracy guarantees. Retain source filename/revision, sheet/page, drawing number, layer/block/entity mapping, BOQ item ID, measurement method, original and normalized units, conversion factor, net quantity, allowance, gross quantity, source URL/quotation, reviewer and confidence. Never overwrite original source values.


## 11. Vendor prequalification and material submittal controls

### Vendor/company prequalification

Use the project/client checklist as the controlling requirement. Typical evidence categories, only where required, include legal registration, tax/VAT registration, company profile, organization and key personnel, quality/HSE/environment certifications, relevant project references, manufacturing/factory capability, local service/support, manufacturer authorization, insurance/financial capacity and after-sales support. Record document issuer, reference number, scope, issue/expiry date, source file and verification status. An expired, out-of-scope or unverifiable certificate is not evidence of current compliance. Distinguish vendor qualification from product/manufacturer/material approval.

### Material/product submittal

Build one submittal record per distinct material/product or technically identical approved group. Map every requirement to a specification clause, drawing, schedule, approved-makes list or client checklist. Typical evidence, where applicable, includes datasheets/catalogues, model and part number, technical compliance statement, material grade/composition, dimensions, pressure/temperature ratings, performance/selection calculations, certificates, test reports, origin, warranty, installation/storage/handling instructions, O&M data, samples/mock-ups and SDS/MSDS. For engineered packages, include the selection sheet and complete Section 7 equipment checks.

The compliance matrix must show specified requirement, offered data, status (`Comply`, `Deviation`, `Not stated`, `Not applicable`), evidence filename/page and action. A blank datasheet field is `Not stated`, not presumed compliant. A generic certificate does not prove a particular model or batch complies unless its scope and traceability support that conclusion.

### Document control and approval status

Retain the user's official forms and revision conventions. Cross-reference each populated field to supplier evidence. Never fabricate certificates, signatures, stamps, consultant responses or approval dates. Use controlled statuses such as `Draft`, `For Engineer Review`, `Ready for Engineer Signature`, `Submitted` (only with submission evidence), `Under Consultant Review`, `Revise and Resubmit`, `Approved as Noted`, and `Approved` (only with actual consultant response). A prepared package is not a consultant approval and does not authorize procurement/installation unless the contract's formal release process confirms it.
