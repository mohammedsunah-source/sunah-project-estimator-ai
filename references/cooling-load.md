# Cooling load — how the estimator uses it

Use this module when a BOQ, schedule or request involves cooling capacity, cooling-load figures, TR/kW/BTU-h values, or a request to calculate cooling loads.

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. Boundary

- This estimator does **not** calculate building cooling loads. A load calculation is a design task.
- If the engineer asks for a load calculation, use the separate SUNAH Cooling Load AI skill where it is available, or follow the HVAC rules in `engineering.md` (ASHRAE methods, separate sensible and latent loads, envelope/solar/people/lighting/equipment/ventilation/infiltration breakdown, recorded design conditions, room → zone → floor → building aggregation). Label the result as a preliminary calculation for engineer review.
- Never use rule-of-thumb ratios (for example area per TR) as a measured or calculated load. If the engineer asks for one as a rough check, show it as `Assumed — benchmark` with its source, and keep it out of quantities and pricing.

## 2. What the estimator does with cooling capacity

- Reads scheduled equipment capacities from the design documents (equipment schedules, drawings, specifications) and records their source and rating conditions.
- Checks that capacities agree between the equipment schedule, the BOQ and each quotation, at the same rating conditions. A mismatch is a technical clarification, not something to correct silently.
- Checks unit conversions: `1 TR = 12,000 BTU/h` (definition) ≈ `3.517 kW`. Keep the original unit and value.
- Checks the heat balance between capacity, flow and ΔT where flow is scheduled (`chilled-water.md`, Section 3).
- Prices equipment only at the scheduled duty. Do not upsize or downsize equipment to match a different load.

## 3. Missing or conflicting capacity data

If capacity, rating conditions or duty/standby arrangement are missing or conflict between documents, mark the item `HOLD — capacity clarification required` and list it in the clarifications register. Do not price it as if the data were confirmed.
