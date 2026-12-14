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

## 6. Ductwork sheet-metal area, thickness, and weight (mandatory)

Whenever duct surface area is measured from drawings or schedules, the estimator must continue the calculation chain and determine sheet thickness and sheet-metal weight. Area-only duct takeoff is incomplete when the information required for the next stages is available.

### 6.1 Measurement basis
- Derive duct dimensions from explicit duct size labels, schedules, or verified source data; do not infer width, height, or diameter from unrelated plotted geometry.
- For each straight duct segment, use centerline length multiplied by the developed perimeter of the duct cross-section.
- Rectangular duct surface area: `A = 2 × (W + H) × L`.
- Circular duct surface area: `A = π × D × L`.
- Keep dimensions consistent and convert to metres before reporting area in `m²`.
- State whether the measured area includes fittings, transitions, elbows, offsets, branches, plenums, end caps, and connection allowances. Do not silently treat straight-run area as total fabricated surface area.
- Avoid double-counting shared faces, overlapping segments, duplicate entities, or fitting geometry already included in another takeoff item.

### 6.2 Thickness selection — SMACNA
- Use the applicable project-specified edition of **SMACNA HVAC Duct Construction Standards — Metal and Flexible** as the primary construction reference for duct sheet thickness and reinforcement selection.
- Select thickness using the applicable duct type and shape, maximum cross-sectional dimension/diameter, specified positive or negative pressure class, construction type, joint/seam system, reinforcement requirements, and applicable table notes.
- Apply the correct SMACNA table for rectangular or round ductwork; do not transfer a table or rule from one construction type to another.
- Check reinforcement spacing, tie rods, stiffeners, transverse joints, and panel limits as required by the selected construction standard.
- Do not invent a generic gauge-to-thickness mapping or select thickness from duct width alone.
- Record the exact standard title, edition, table/figure identifier, row/column or selection criteria, and any applicable notes used for every thickness selection. Verify these against a legitimate copy of the standard; never fabricate clause or table references.
- If the contract specification, project pressure class, material, or required selection input is missing, flag the item as pending engineering clarification. Do not silently assume a pressure class or claim compliance.
- If project specifications impose stricter requirements than the referenced standard, identify the governing requirement and document the resolution.
- Use `scripts/duct_mass.py` with `templates/duct_material_specs.csv` and `templates/smacna_gauge_lookup.csv` for the evidence-gated thickness/gauge and theoretical net sheet-mass stage. Match by SMACNA edition, material and grade, pressure class (Pa), construction type, duct shape, and dimension interval. Only a single exact approved row may be used; never interpolate, infer, or fall back to a generic gauge.

### 6.3 Sheet-metal weight calculation
- Calculate base sheet-metal mass from the measured developed surface area, selected actual thickness, and verified material density:
  `Mass (kg) = Area (m²) × Thickness (m) × Density (kg/m³)`.
- Convert thickness from millimetres to metres before calculation: `t(m) = t(mm) / 1000`.
- Use a traceable density for the specified material and grade (for example, galvanized steel, stainless steel, or aluminium). Do not assume one density for all materials.
- Where a verified manufacturer or project material datasheet provides mass per unit area, it may be used as an alternative basis; record its source and ensure it corresponds to the selected material and thickness.
- Calculate straight duct sheet mass separately from fittings, flanges, corner pieces, stiffeners, reinforcement, hangers, sealants, and accessories unless their geometry/mass is explicitly included and supported by data.
- Do not apply an unexplained blanket percentage for reinforcement or fittings. If an allowance is requested, show it as a separate, clearly labelled estimate with its basis and uncertainty.
- Report net sheet mass and any separately quantified additions; show the total only when the included components are clear.

### 6.4 Mandatory duct takeoff output
For each duct size/type/pressure-class group, provide at minimum:
- Duct shape and material/grade.
- Width × height or diameter, and measured length.
- Developed surface area (`m²`) and the measurement basis.
- Pressure class and construction type.
- Selected thickness (`mm`) and gauge only when a verified gauge conversion is available.
- SMACNA edition and exact table/selection reference.
- Material density (`kg/m³`) or verified mass-per-area source.
- Sheet-metal mass (`kg`), plus separately itemized reinforcement/fittings/accessories where quantified.
- Status and notes for missing inputs, assumptions, exclusions, and engineering review.

The Excel workbook/report must expose the calculation chain so a reviewer can trace each result from drawing/schedule dimensions → length and surface area → SMACNA thickness selection → material density → mass. Preserve formulas and source references where practical; do not output only an unexplained final weight.

### 6.5 Validation and failure handling
- Add tests for rectangular and circular area, unit conversions, multiple material densities, thickness lookup boundaries, pressure-class changes, reinforcement rules, missing inputs, unsupported duct types, and duplicate geometry.
- Test dimensional consistency and verify known hand-calculated cases independently.
- Ensure missing or ambiguous pressure class, material, dimensions, or standard table data produces a clear HOLD/NEEDS INPUT status rather than a guessed thickness or weight.
- Regression-test existing duct area takeoff and unrelated BOQ workflows.
- Do not state that the duct-weight feature is implemented or validated until the relevant code and tests have actually been changed and executed.

## 7. Definition of done
A change is complete only when it is traceable, appropriately tested, reviewed for unintended effects, documented, and honest about uncertainty. A successful script exit alone does not establish engineering correctness.
