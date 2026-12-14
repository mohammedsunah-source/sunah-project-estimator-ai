# Engineering Standards and Calculations

## Purpose
Authoritative engineering rules for SUNAH Project Estimator AI. These instructions govern engineering calculations; they do not replace project specifications, authority requirements, or professional review.

## Governing documents
- Apply the adopted Saudi Building Code (SBC) and local authority requirements where the project is in Saudi Arabia.
- Apply the relevant ASHRAE standards/handbooks for HVAC, ventilation, psychrometrics, and load calculations.
- Apply IPC only where contractually adopted or otherwise applicable to the plumbing scope and jurisdiction.
- Apply discipline-specific standards such as SMACNA, NFPA, ASTM, ASME, and manufacturer instructions only within their scope.
- Record exact edition/year and clause, table, or equation when verified. Never fabricate a citation or assume the latest edition is automatically the contract edition.
- If documents conflict, record the conflict and governing hierarchy for engineer/client resolution.

## Calculation protocol
1. Identify scope, design criteria, system boundary, and governing standard.
2. Inventory inputs and classify each as extracted, user-provided, manufacturer-provided, code default, engineering assumption, calculated, or unknown.
3. Validate units, ranges, completeness, and physical plausibility.
4. State equations, symbols, units, conversion factors, and source references.
5. Preserve source inputs; store derived values separately.
6. Show intermediate calculations sufficient for independent reproduction.
7. Apply rounding only at the final reporting stage.
8. Run independent reasonableness and dimensional checks.
9. Report limitations, exclusions, uncertainty, and unresolved items.

## HVAC
- Separate sensible and latent loads where applicable.
- Break down envelope conduction, solar gain, people, lighting, equipment, ventilation, and infiltration.
- Record indoor/outdoor design conditions, orientation, schedules, occupancy, ventilation, construction properties, shading, and diversity.
- Prevent double counting and verify psychrometric consistency.
- Aggregate room → zone → floor → building without losing traceability.
- Do not silently treat unconditioned areas as conditioned or include them in totals.

## Duct construction and sheet-metal mass
- Use the contract/project-adopted SMACNA edition and the correct rectangular or round construction tables for the specified pressure class and construction type.
- Thickness/gauge selection must match material and grade, pressure class (Pa), construction type, duct shape, and the applicable maximum-dimension interval. Never infer thickness from duct size alone or use a generic gauge conversion.
- The controlled lookup in `templates/smacna_gauge_lookup.csv` must retain exact SMACNA edition, table/page, gauge, actual thickness, and reinforcement details. The material specification in `templates/duct_material_specs.csv` must retain the approved project specification and density source.
- Only one exact approved lookup row may be used. Missing, unapproved, overlapping, or contradictory inputs must remain Pending; do not interpolate or guess.
- Calculate theoretical net sheet mass as `m² × (thickness_mm / 1000) × density_kg_m³`. Keep reinforcement, flanges, ties, accessories, insulation, and wastage separate unless individually quantified.
- `scripts/duct_mass.py` records source and approval declarations but cannot independently authenticate a supplied standard reference or approval. Engineer review remains mandatory.

## Hydraulics
- State whether Darcy–Weisbach, Hazen–Williams, or another method is used and why it is applicable.
- Record flow, pipe internal diameter, material/roughness, fluid properties, velocity, Reynolds number where relevant, fittings, minor losses, static head, equipment requirements, and critical path.
- Verify pressure rating, pump duty point, velocity criteria, and units against project requirements.

## Units and acceptance
- Use dimensionally consistent equations and explicit units in every input/output.
- Reject or flag impossible, negative, missing, or incompatible inputs.
- Never present an estimate as approved-for-construction design.
- A calculation is not verified until its inputs, method, result, and checks have been reviewed.
