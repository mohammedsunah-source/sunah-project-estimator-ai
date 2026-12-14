# Chilled-water systems — takeoff, checks and estimating

Use this module for chilled-water (CHW) and district-cooling networks: pipework, fittings, valves, insulation, chillers, pumps, coils (AHU/FAHU/FCU), heat exchangers/ETS, expansion and pressurization, water treatment, BTU meters and controls.

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. Scope boundary

- The estimator measures, checks and prices a CHW system that has already been designed. It does **not** size the network, select pipe diameters or select equipment.
- A hydraulic calculation (flow, velocity, pressure drop, pump head) is produced only when the engineer asks for it and supplies the design inputs. Follow the Hydraulics rules in `engineering.md`: state the method (Darcy–Weisbach, Hazen–Williams or other) and why it applies, and record flow, internal diameter, material/roughness, fluid properties, fittings, minor losses, static head and the critical path. Label the result `Calculated — preliminary, engineer review required`; it is never a design approval.
- Design criteria (velocity limits, pressure-drop limits, ΔT, glycol percentage, pressure class) come only from the project specification, design basis or the engineer. Never assume a value.

## 2. Pipework measurement

- Identify nominal size, material, schedule/class, pressure rating and jointing method; measure on the contract-defined centerline/developed-length basis.
- Separate risers, headers, branches, buried and exposed runs, plant-room pipework, fittings, valves and specials.
- Plan takeoff excludes vertical runs that are not drawn (risers, drops, equipment connections). Add them only from an approved vertical-run schedule (`--risers`, `templates/vertical_run_schedule_template.csv`); never estimate them. See `drawing-takeoff.md`.
- Insulation and cladding: measure by pipe size and insulation thickness/material as specified; keep it separate from the pipe quantity.
- Valves, strainers, balancing/PICV valves, air vents, drains, flexible connectors and gauges: count by type, size and rating from schedules or details only.
- Supports: from approved spacing/detail; otherwise an `Assumed` or `Pending input` item (`cost-buildup.md`).

## 3. Consistency checks (screening only)

Use these checks to find conflicts between the equipment schedule, the BOQ and quotations. They do not replace the designer's calculation.

- Heat balance: `Q (kW) = ṁ (kg/s) × cp (kJ/kg·K) × ΔT (K)`, with `ṁ = ρ × V̇`. Take ρ and cp for the actual fluid (water or the specified glycol mixture) at its temperature from a cited property source or the manufacturer, and record the source. If the scheduled capacity, flow and ΔT do not agree, raise a technical clarification; do not correct the schedule.
- Capacity units: `1 TR = 12,000 BTU/h` (definition) ≈ `3.517 kW`. Keep the original unit beside any converted value.
- Compare capacities only at the same rating conditions (entering/leaving water temperatures, ambient or condenser conditions). A capacity quoted at other conditions is `Not stated` until the supplier gives a selection at the project conditions.

## 4. Equipment

For chillers, pumps, AHU/FAHU/FCU, heat exchangers and packaged units, apply `equipment-technical-review.md` before treating any quotation as technically compliant. Count equipment only from tagged items, with capacity, duty/standby arrangement and schedule reference.

## 5. Testing, flushing and commissioning

Pressure testing, flushing, chemical cleaning, water treatment and hydronic balancing are separate cost lines. Use `testing-commissioning.md`.

## 6. Cooling load link

The cooling load drives the design but is not calculated by this estimator. See `cooling-load.md`.
