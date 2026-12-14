# Cost build-up, allowances and labour

Use this module to build the estimate from priced quantities (workflow F): allowances, labour, indirects, overheads, contingency, profit and tax.

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. Cost codes

Where data exists, calculate separately and retain the following cost codes (use `Not applicable` where excluded):
- Materials and equipment
- Installation labour
- Supports, hangers, inserts and accessories
- Insulation, cladding and protective coatings
- Consumables, tools and small plant
- Testing, flushing, chemical cleaning, disinfection, pressure testing, TAB, pre-commissioning and commissioning
- Logistics, freight, customs/duties, handling, offloading and storage
- Subcontractors and specialist vendors
- Temporary works, scaffolding, lifting and access equipment
- Shop drawings, coordination/BIM deliverables, builders-work drawings and as-built/O&M documentation
- Spare parts, special tools and consumables required by contract (including stated 2-year operational spare parts where specified)
- Authority approvals, inspections, permits and certification (e.g., Civil Defense / municipality / utility authorities only where applicable and contractually in scope)
- Site establishment, supervision, HSE, QA/QC, testing resources and project indirects
- Corporate/site overheads, contingency/risk allowance, bonds/insurance/financing where applicable, and profit/markup
- Taxes/VAT shown separately

Show the basis for each percentage or allowance. Do not double-count items already included in supplier rates. Distinguish direct cost, project indirects, corporate overhead, contingency, markup/profit, and tax. Spare parts, authority fees, shop drawings and as-builts must be checked against contract scope; do not assume they are always included.

## 2. Quantity states and allowances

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

## 3. Labour and productivity

`Base man-hours = measured install quantity × approved productivity (man-hours per unit)`

`Adjusted man-hours = base man-hours × justified access/working-condition factors`

Record trade/crew composition, unit of production, productivity source/date, installation method, shift, workface constraints, equipment/access requirements and supervision inclusion. Height, confined-space access, congestion, night work, permits, remote logistics and phased working may affect productivity. Avoid overlapping factor stacking.

If project productivity/history is unavailable, present a low/base/high scenario only where a defensible source or engineer-provided range exists. Otherwise mark `Pending productivity input` or show an editable `Assumed` value explicitly identified as unbenchmarked.

## 4. MEP cost completeness checklist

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

## 5. Related modules

Testing and commissioning cost lines: `testing-commissioning.md`. Final report: `estimate-report.md`.
