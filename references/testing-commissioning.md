# Testing, commissioning and handover

Use this module to scope, measure and price testing and commissioning work: pressure testing, flushing, chemical cleaning, disinfection, duct leakage testing, testing-adjusting-balancing (TAB), pre-commissioning, commissioning, integrated systems testing and handover documents.

This module is part of the SUNAH Project Estimator AI skill. The operating principles, mode selection, and approval/security gates in `SKILL.md` always apply. Never invent quantities, prices, standards clauses, test results, or approvals; classify every value (Measured, Document-derived, Inferred, Assumed, Unverified) and keep its source.

## 1. Scope comes from the contract

- Take the required tests, test methods, pressures, durations, acceptance criteria, witnesses and documents only from the specification, the approved inspection and test plan (ITP), the approved method statement, the manufacturer's instructions or the authority requirements that apply to the project. Never assume a test pressure, duration or acceptance criterion.
- Record for each test: system, test type, governing document and clause (only when verified), responsible party (contractor, specialist, supplier, authority), witnesses, and the record that will prove completion.
- If the documents do not say who carries out or pays for a test (for example an authority inspection or a third-party commissioning agent), mark it `Scope clarification required`. Do not assume it is the contractor's scope.

## 2. Typical items to check, by system

Include only what applies to the project scope:

- **Chilled water / hydronic:** hydrostatic pressure test, flushing, chemical cleaning, water treatment, hydronic balancing.
- **Ductwork / air side:** duct leakage testing where specified, air balancing (TAB), fan and AHU performance checks, damper and fire-damper tests.
- **Plumbing and drainage:** pressure test of water pipework, disinfection, drainage tests, pump tests.
- **Fire protection:** hydrostatic tests, flushing, fire pump acceptance test, alarm valve and flow switch tests, authority (e.g. Civil Defense) inspection where applicable and in scope.
- **Electrical:** insulation resistance and continuity tests, earthing tests, panel and protection tests, as specified.
- **Controls / BMS and integration:** point-to-point checks, sequence-of-operation tests, integrated systems testing where specified.
- **Handover:** test reports, commissioning records, as-built drawings, O&M manuals, training, spare parts and special tools only where the contract requires them.

## 3. Pricing

- Price testing and commissioning as separate cost lines (`cost-buildup.md`): labour, specialist subcontractors, test equipment, water/chemicals, consumables, temporary connections, re-testing risk, authority/third-party fees only where in scope.
- Check whether a supplier or subcontractor rate already includes testing or commissioning support before adding it, to avoid double counting.
- Where no project basis exists for a test cost, show an editable `Assumed` scenario with its basis, or mark it `Pending input`.

## 4. Status and honesty

- Never state that a test passed, a system was commissioned or a certificate was issued without the actual signed record.
- Use controlled statuses: `Not started`, `Planned`, `Test record received — for review`, `Accepted` (only with the signed acceptance record), `Failed — retest required`.
