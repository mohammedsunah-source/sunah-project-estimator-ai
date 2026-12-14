# BOQ and Quantity Takeoff Rules

## Objective
Produce traceable quantities and reconcile drawing takeoff, schedules, and BOQ without concealing discrepancies.

## Quantity provenance
Every quantity must trace to one or more of:
- Drawing entity/block and source file/handle
- Schedule or specification reference
- User-provided quantity
- Explicit engineering assumption
- Documented calculation

Store description, item code, unit, quantity, source reference, measurement method, and status.

## Duplicate and conflict detection
- Detect exact duplicates, near-duplicate descriptions, repeated drawing references, overlapping geometry, repeated schedules, and conflicting dimensions.
- Normalize descriptions and units for comparison without destroying the original wording.
- Flag suspected duplicates with evidence and confidence; never automatically delete, merge, or suppress them.
- Distinguish duplicate records from legitimate repeated installations or identical items at different locations.
- Detect unit mismatches and convert only with an explicit, dimensionally valid conversion.

## Measurement rules
- Keep gross, net, waste, fittings/accessories, and contingency quantities separate.
- Apply waste factors only when specified by the contract, project rule, or user; record rate and basis.
- Do not invent accessories, supports, valves, fittings, or allowances.
- State measurement rules for linear, area, volume, count, weight, and assembly quantities.
- For rectangular duct straight sections, sheet-metal surface area may be calculated as 2 × (width + height) × length with consistent units; elbows, transitions, fittings, and waste must be measured separately unless a documented method says otherwise.
- When duct procurement/BOQ requires kg, continue from developed area with `scripts/duct_mass.py` and the approved material-specification/SMACNA lookup templates. Match item ID, SMACNA edition, material/grade, pressure class, construction type, shape, and dimension interval. Use only one approved exact lookup row; missing or ambiguous data remains Pending.
- Theoretical net sheet mass = developed area (m²) × actual thickness (mm) / 1000 × verified material density (kg/m³). Keep reinforcement, flanges, ties, accessories, insulation, and wastage separate; do not add blanket percentages or infer gauge/thickness.

## Reconciliation
- Compare drawing takeoff with BOQ and schedules by item, unit, location, and scope.
- Report matched, unmatched, excess, short, duplicate-suspect, excluded, and unresolved quantities.
- Show variance as absolute quantity and percentage where meaningful.
- Never force a match by changing source quantities or units silently.
- Preserve original BOQ descriptions and quantities alongside normalized values.

## Deliverables
Provide a summary, detailed takeoff, source traceability, assumptions, exclusions, duplicate register, unit conversions, and reconciliation log. Mark incomplete source coverage prominently.
