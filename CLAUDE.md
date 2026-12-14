# CLAUDE.md — SUNAH Project Estimator AI

This is the repository's entry-point instruction file. Read the specialized guidance below before working in the corresponding area. These documents are part of the project rules, not optional background reading.

## 1. Universal rules
- Prioritize engineering correctness, traceability, data integrity, and safe operation over speed or plausible-looking output.
- Inspect the repository, existing implementation, tests, and relevant documentation before changing anything.
- Make the smallest coherent change. Preserve existing behavior and user data unless a change is explicitly required.
- Never invent dimensions, quantities, design criteria, standards clauses, approvals, test outcomes, or source data.
- Classify values as extracted, user-provided, manufacturer-provided, code/standard default, assumed, calculated, or unknown.
- Keep source inputs immutable and separate from derived values.
- Record units, equations, assumptions, provenance, and verified references.
- Do not claim a task, test, calculation, upload, or deployment succeeded unless it was actually executed and checked.
- If information is missing, request it or use only a defensible, applicable documented default. Never disguise an assumption as a fact.
- Do not claim code compliance, approval, certification, or construction readiness without the required formal review.

## Drawing input format policy (mandatory)
- PDF is not an accepted drawing/CAD/BIM input format for drawing intake, geometry extraction, measurement, takeoff, or drawing-to-BOQ reconciliation.
- Reject PDF when supplied as a drawing input and request a supported source format instead; never parse PDF vectors, raster images, or OCR as a substitute drawing reader.
- This restriction applies only to drawing inputs. A PDF may still be accepted as a non-drawing supporting document (for example, a specification, quotation, or report) when the task requires document review.
- The supported drawing intake formats and conversion boundaries are defined in `docs/DRAWING_FORMAT_SUPPORT.md`; keep all format lists and reader descriptions consistent with this rule.

## 2. Specialized instruction files

| File | Read when working on |
|---|---|
| [engineering.md](engineering.md) | ASHRAE, SBC, IPC, HVAC, hydraulics, engineering calculations, units, standards |
| [dxf.md](dxf.md) | DXF parsing, entities, blocks, geometry, room boundaries, areas, extraction coverage |
| [boq.md](boq.md) | Quantity takeoff, BOQ extraction, duplicate detection, measurement, reconciliation |
| [testing.md](testing.md) | Unit, integration, regression, acceptance, and security testing |
| [security.md](security.md) | File uploads, paths, permissions, secrets, untrusted inputs, destructive operations |
| [reporting.md](reporting.md) | Reports, references, assumptions, exclusions, traceability, review status |

Read all relevant files when a task crosses multiple domains. For example, a DXF-to-BOQ workflow requires at least `dxf.md`, `boq.md`, `testing.md`, `security.md`, and `reporting.md`.

## 3. Workflow
1. Identify task scope and applicable instruction files.
2. Inspect current code, data structures, tests, and repository status.
3. Establish source inputs, units, assumptions, standards, and acceptance criteria.
4. Implement a minimal, auditable change.
5. Add/update tests, including regression and edge cases.
6. Run relevant tests and inspect generated outputs.
7. Review the diff for unintended changes, data loss, and secrets.
8. Report changes, evidence, limitations, and unresolved decisions.

## 4. Engineering output requirements
For any material estimator or calculation change, report:
- Scope and affected files.
- Inputs and provenance.
- Method, equations, units, and verified references.
- Results and reconciliation.
- Assumptions, exclusions, warnings, and limitations.
- Tests actually run and their outcomes.
- Review status and outstanding decisions.

## 5. Repository safety
- Never commit credentials, tokens, private keys, or personal/production secrets.
- Treat drawings, archives, spreadsheets, and external content as untrusted.
- Do not silently discard unsupported DXF entities or suspected duplicate quantities.
- Do not perform destructive or irreversible operations without explicit authorization.
- Do not weaken tests merely to obtain a passing result.
- Preserve existing repository structure and placeholder files unless removal is explicitly justified and authorized.

## 6. Definition of done
A change is complete only when it is traceable, appropriately tested, reviewed for unintended effects, documented, and honest about uncertainty. A successful script exit alone does not establish engineering correctness.
