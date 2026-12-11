# CLAUDE.md — SUNAH Project Estimator AI

This file defines the engineering, calculation, data-integrity, testing, and security rules for all work in this repository. Apply these rules to every change, whether made by a human or an AI coding agent.

## 1. Core operating rules

- Treat this repository as an engineering estimation system: correctness, traceability, and conservative handling of uncertainty take priority over speed or plausible-looking output.
- Inspect the existing implementation, project structure, conventions, and tests before changing anything.
- Make the smallest coherent change that solves the stated problem. Do not rewrite unrelated modules or silently change established behavior.
- Never invent drawing data, quantities, dimensions, design conditions, code requirements, test results, or project approvals.
- Distinguish clearly between **measured/extracted**, **user-provided**, **code-based default**, **assumed**, **calculated**, and **unknown** values.
- If required information is missing, identify it explicitly. Use a documented, applicable code-based default only when the project rules permit it; record the source, edition, clause/table where available, applicability, and assumption.
- Do not describe a calculation, test, upload, or deployment as successful unless it was actually executed and its result was checked.

## 2. Engineering codes and standards

Apply the governing requirements appropriate to the system, project location, contract, and authority having jurisdiction.

- **ASHRAE**: HVAC design criteria, load calculations, psychrometrics, ventilation, and related HVAC methods where applicable.
- **Saudi Building Code (SBC)**: applicable Saudi regulatory and building requirements.
- **IPC**: plumbing design and calculations where contractually or jurisdictionally applicable.
- Apply other project-specified standards (for example, SMACNA, NFPA, ASTM, ASME, or manufacturer requirements) only within their relevant scope.
- Never imply that one standard governs every discipline or overrides the adopted local code or contract documents.
- Record the standard name, edition/year, relevant section/table/equation, and any project-specific deviation. Do not fabricate clause numbers or citations.
- Where requirements conflict, flag the conflict and identify the governing hierarchy for review; do not silently choose one.

## 3. Calculations, units, and traceability

Every engineering calculation must be reproducible and auditable.

- Document the governing equation, variable definitions, input values, units, conversion factors, assumptions, and source/reference.
- Use dimensionally consistent equations. Convert inputs to a consistent unit system before calculation and label output units explicitly.
- Preserve meaningful precision during intermediate calculations; apply rounding only at the documented output stage.
- Validate input ranges and reject or flag impossible, negative, missing, or incompatible values where physically or technically invalid.
- Show enough intermediate results to allow an independent reviewer to reproduce the result.
- Keep source inputs separate from derived values. Never overwrite original extracted or user-provided data with calculated values.
- State the calculation method and limitations. Do not present estimates as verified design or construction values.

## 4. DXF extraction and drawing integrity

DXF processing must be loss-aware and auditable.

- Do not silently discard entities, layers, blocks, inserts, attributes, dimensions, polylines, hatches, or other drawing content.
- Preserve block references and account for nested blocks, transforms, rotation, scale, and insertion points when interpreting geometry.
- Record unsupported, ignored, invalid, or unclassified entities with entity type, handle/identifier when available, layer, and reason.
- Report extraction coverage and warnings. A partial extraction must never be represented as a complete takeoff.
- Detect duplicate geometry and overlapping or conflicting entities without deleting them automatically.
- Respect units, drawing scale, coordinate systems, and external references; flag unknown or ambiguous drawing units.
- Keep the source DXF unchanged. Any normalized or transformed representation must be a separate, traceable output.
- Add regression fixtures for every fixed DXF parsing defect and edge cases for malformed or unusual entities.

## 5. BOQ and quantity takeoff integrity

- Detect duplicate line items, repeated drawing references, overlapping quantities, inconsistent descriptions, unit mismatches, and conflicting dimensions.
- Do not automatically merge or delete suspected duplicates. Report the evidence and retain source references for review.
- Track each quantity to its drawing, entity/block, schedule, user input, or explicit assumption.
- Keep gross, net, waste, fittings/accessories, and contingency quantities distinct. Do not add waste or accessories unless the applicable rule or user instruction specifies them.
- Normalize units before comparing quantities; never compare unlike units without an explicit conversion.
- Reconcile drawing takeoff, BOQ, and schedules. Report variances, exclusions, and unresolved conflicts.
- Make exclusions and scope boundaries visible in the output.

## 6. HVAC calculations

- Separate **Sensible Load** and **Latent Load** at room, zone, floor, and building levels wherever the calculation method requires it.
- Show component contributions (for example, envelope, solar, people, lighting, equipment, ventilation, and infiltration) rather than hiding them in an unexplained total.
- Document indoor/outdoor design conditions, orientation, schedules, occupancy, ventilation rates, construction properties, shading, and all other material inputs.
- Identify whether each input is drawing-derived, user-provided, manufacturer-provided, or an adopted code/standard default.
- Cite the applicable ASHRAE/SBC source and edition for default assumptions. Never invent a reference.
- Check psychrometric consistency, diversity/schedules, ventilation treatment, and unit conversions; avoid double-counting loads.
- Report room, zone, floor, and building totals with consistent aggregation and explain exclusions or unconditioned areas.

## 7. Hydraulic calculations

- Document the applicable flow, continuity, velocity, pressure, head, and friction-loss equations and the selected method.
- Define all variables and units. Record pipe internal diameter, material/roughness, fluid properties, temperature where relevant, and fitting/accessory assumptions.
- Identify the friction method used (for example, Darcy–Weisbach or Hazen–Williams) and justify its applicability; do not mix methods or coefficients without explanation.
- Include major and minor losses, static head, equipment pressure requirements, and the critical path when applicable.
- Check flow/velocity limits, pressure ratings, pump duty point, and unit consistency against project criteria and applicable standards.
- Present the calculation path and assumptions so another engineer can independently verify the result.

## 8. Testing and quality assurance

Every code change must be tested proportionately to its risk.

- Run relevant existing tests before and after changes when feasible; report commands and actual outcomes.
- Add or update **regression tests** for every bug fix.
- Include **edge-case tests** for empty inputs, missing fields, malformed files, unit boundaries, extreme values, duplicate/conflicting data, and unsupported entities as relevant.
- Test failure paths and validation messages, not only successful inputs.
- Use deterministic fixtures and avoid tests that depend on network access or undocumented external state.
- Do not weaken, skip, delete, or loosen a test merely to make a change pass without documenting and justifying the reason.
- Review generated reports/workbooks and representative outputs, not only process exit codes.
- If tests cannot be run, state exactly what was not run and why. Never claim unexecuted tests passed.

## 9. Security and data protection

- Never commit API keys, access tokens, passwords, private keys, credentials, personal data, or production secrets.
- Read secrets from environment variables or an approved secret manager. Provide safe placeholders in examples and documentation.
- Do not print secrets in logs, exceptions, test snapshots, reports, or CI output.
- Validate and constrain file paths and uploaded inputs. Treat DXF files, archives, spreadsheets, and external content as untrusted input.
- Avoid unsafe deserialization, shell injection, path traversal, and unbounded resource consumption.
- Use least-privilege permissions for tokens and integrations.
- If a secret is exposed, do not merely delete it from the latest commit: report it and rotate/revoke it.

## 10. Version control and change review

- Do not treat a change as accepted or production-ready until it has been reviewed and relevant tests have passed.
- Prefer focused commits with descriptive messages. Keep generated artifacts and unrelated formatting changes out of functional commits.
- Inspect the diff for unintended changes, deleted files, accidental data loss, and secrets before committing.
- Preserve existing user data, repository structure, and intentional placeholder files unless removal is explicitly required and justified.
- Do not force-push, rewrite shared history, or merge a pull request without explicit authorization.
- For material changes, summarize the purpose, affected files, engineering impact, test evidence, known limitations, and required reviewer decisions.
- Keep documentation and examples synchronized with behavior changes.

## 11. Required reporting format

For engineering or estimator changes, report:

1. **Scope** — what changed and what did not change.
2. **Inputs and provenance** — extracted, user-provided, assumed, defaulted, and unknown data.
3. **Method** — equations, units, standards, editions, and references.
4. **Results** — outputs with units and appropriate precision.
5. **Warnings and reconciliation** — missing data, conflicts, unsupported content, and exclusions.
6. **Verification** — tests executed, results, and any tests not run.
7. **Review status** — unresolved decisions and whether the change is ready for review (not self-approved).

## 12. Definition of done

A change is complete only when its scope is clear, calculations and assumptions are traceable, source data is preserved, relevant regression and edge-case tests are addressed, security checks are considered, the diff is reviewed, and limitations are disclosed. Engineering outputs must never conceal uncertainty behind false precision.
