# MEP estimating methodology — general rules and module index

This file holds the general measurement rules. The detailed procedures are split into one module per topic in this folder; read the module for the task in hand, and read this file before any takeoff or pricing.

## Module index

| Module | Covers |
|---|---|
| `boq-reconciliation.md` | BOQ intake, unknown-unit research, BOQ validation, drawing-to-BOQ reconciliation and tolerances |
| `drawing-takeoff.md` | DXF/IFC drawing intake, PDF prohibition, layer/block mapping, measured takeoff |
| `bundled-scripts.md` | All bundled scripts and their options |
| `ductwork.md` | Duct length, developed area, SMACNA thickness/gauge, sheet-metal mass |
| `chilled-water.md` | Chilled-water / district-cooling pipework, consistency checks, equipment link |
| `cooling-load.md` | How cooling capacity is used and checked; load calculation boundary |
| `plumbing-drainage.md` | Water supply, drainage, fixtures, pumps and tanks |
| `fire-protection.md` | Sprinklers, hydrants, fire pumps, clean agent |
| `electrical.md` | LV distribution, cables, containment, lighting and small power |
| `testing-commissioning.md` | Pressure tests, flushing, TAB, commissioning, handover |
| `pricing-quotations.md` | Pricing source, price normalization, tax/freight research, TBE/CBE |
| `equipment-technical-review.md` | Technical review of chillers, AHUs, pumps and other packages |
| `cost-buildup.md` | Cost codes, allowances, labour productivity, cost-completeness checklist |
| `material-submittals.md` | Vendor prequalification and material submittal packages |
| `procurement-workflow.md` | Supplier discovery, Gmail/Outlook RFQs, commercial eligibility gate |
| `email-monitoring-workflow.md` | Scheduled supplier-email monitoring |
| `estimate-report.md` | Report content, confidence and provenance |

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
- Equipment: count only identifiable tagged equipment and record capacity, duty/standby arrangement, model and schedule reference where available.
- Supports: calculate from approved spacing/detail/specification; otherwise create a separate assumption or pending item.
- Tabular schedules: retain workbook/CSV filename, sheet, row, tag, description, unit, quantity and revision. Reconcile schedule quantities against drawings and BOQ; do not double count.
- System-specific measurement rules: ductwork in `ductwork.md`, plumbing in `plumbing-drainage.md`, fire protection in `fire-protection.md`, chilled water in `chilled-water.md`, electrical in `electrical.md`.
