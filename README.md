<p align="center"><img src="assets/sunah-banner.png" alt="SUNAH Project Estimator AI" width="820"></p>

# SUNAH Project Estimator AI

**Current editable source version:** v1.13.0 (see the version field in [SKILL.md](SKILL.md)).

A traceable MEP estimating and procurement skill for BOQ validation, DXF quantity takeoff, drawing-to-BOQ reconciliation, supplier quotation review, commercial comparison, material submittals, and estimate reporting.

> **Use boundary.** This is a screening and estimating aid for engineers. Every quantity, rate, thickness, mass and ranking it produces must be reviewed by a responsible engineer before it is used for pricing, award, submission or construction. Rows marked `Hold`, `Pending`, `Partial`, `Rejected`, `Unmeasured` or `UNSIZED` are not quantities. Passing tests do not certify engineering correctness or code compliance.

## Quick start

Requires Python 3.10+.

```bash
python -m pip install -r requirements.txt
```

One command runs every step whose inputs you give, and writes a summary of what ran, what was skipped and why:

```bash
python scripts/run_estimate.py --out results/ \
  --boq boq.xlsx --sheet BOQ \
  --dxf plan.dxf --mapping mapping.csv \
  --duct-mapping duct_mapping.csv --fittings duct_fittings.csv \
  --material-specs duct_material_specs.csv --smacna-lookup smacna_lookup.csv \
  --quotations quotation_lines.csv
```

Open `results/run_summary.md` first: it lists each step's result, the row statuses it produced (`Calculated`, `Hold`, `Pending`, `Rejected`, ...) and every message. `results/run_manifest.json` records the SHA-256 of each input. Leave out any option you do not have; the step that needs it is reported as skipped. The output folder must be new or empty.

The BOQ and quotation lines can be CSV or Excel `.xlsx` (the header row is found below any title rows; formula cells must have been calculated and saved in Excel; old `.xls` must be saved as `.xlsx`).

The same steps one by one (inputs are your own files; the CSV templates are in [`templates/`](templates/)):

```bash
# 1. Screen the client BOQ (arithmetic, totals, units, duplicates)
python scripts/boq_validate.py boq.csv -o boq_findings.csv

# 2. Inventory the drawing (DXF or IFC; PDF drawings are rejected)
python scripts/drawing_reader.py plan.dxf --output inventory.json

# 3. Layer-mapped takeoff (mapping columns: layer,item_id,measure,unit,...)
python scripts/dxf_takeoff.py takeoff plan.dxf mapping.csv -o takeoff.csv

# 4. Duct developed area, optionally with an approved fittings table, then sheet mass
python scripts/duct_area.py plan.dxf duct_mapping.csv -o duct_area.csv --fittings duct_fittings.csv
python scripts/duct_mass.py duct_area.csv templates/duct_material_specs.csv smacna_lookup.csv -o duct_mass.csv

# 5. Compare drawing takeoff with the BOQ
python scripts/reconcile.py boq.csv takeoff.csv -o reconciliation.csv

# 6. Commercial comparison workbook from supplier quotation lines
python scripts/build_workbook.py quotation_lines.csv --boq boq.csv --reconciliation reconciliation.csv -o comparison.xlsx
```

Each script prints its options with `--help`. Worked examples with inputs and outputs are in [`examples/`](examples/).

What the tool will not do for you: it does not contain SMACNA thickness tables (you transcribe the project-adopted edition into the lookup and approve it), fitting areas (you supply an approved fittings table), or prices. Without those inputs the affected rows stay `Pending` instead of being guessed.

## Repository source of truth

The complete editable source tree is already present at the repository root:
- [`SKILL.md`](SKILL.md) — current skill instructions and version metadata.
- [`scripts/`](scripts/) — Python processing and validation engines, including DXF takeoff, drawing intake, BOQ reconciliation, duct developed-area calculation, and duct sheet-mass calculation.
- [`tests/`](tests/) — regression, adversarial, stress, and drawing-reader integration tests.
- [`references/`](references/), [`templates/`](templates/), [`examples/`](examples/), and [`docs/`](docs/) — engineering methods, input templates, fixtures, and repository documentation.

### Skill modules (`references/`)

The skill instructions are split into one file per task. `SKILL.md` keeps the core rules and routes each task to its module:

| Module | Task |
|---|---|
| [`ductwork.md`](references/ductwork.md) | Duct takeoff, SMACNA thickness and sheet-metal weight |
| [`chilled-water.md`](references/chilled-water.md) | Chilled-water networks |
| [`cooling-load.md`](references/cooling-load.md) | Cooling capacity checks (load calculation boundary) |
| [`boq-reconciliation.md`](references/boq-reconciliation.md) | BOQ intake, validation and drawing-to-BOQ reconciliation |
| [`testing-commissioning.md`](references/testing-commissioning.md) | Testing, commissioning and handover |
| [`drawing-takeoff.md`](references/drawing-takeoff.md) | DXF/IFC drawing intake and takeoff |
| [`plumbing-drainage.md`](references/plumbing-drainage.md), [`fire-protection.md`](references/fire-protection.md), [`electrical.md`](references/electrical.md) | Other MEP systems |
| [`pricing-quotations.md`](references/pricing-quotations.md), [`equipment-technical-review.md`](references/equipment-technical-review.md) | Pricing, quotation normalization, TBE/CBE, equipment review |
| [`cost-buildup.md`](references/cost-buildup.md) | Cost build-up, allowances and labour |
| [`material-submittals.md`](references/material-submittals.md), [`procurement-workflow.md`](references/procurement-workflow.md), [`email-monitoring-workflow.md`](references/email-monitoring-workflow.md) | Submittals, suppliers and email |
| [`estimate-report.md`](references/estimate-report.md), [`bundled-scripts.md`](references/bundled-scripts.md) | Final report and script reference |
| [`estimating-methodology.md`](references/estimating-methodology.md) | General measurement rules and module index |

### Subagents for Claude Code (`.claude/agents/`)

When the repository is opened in Claude Code, eight subagents can take separate parts of the work: five estimating agents, a research agent and two reviewers. They follow the same rules as the skill, read the matching modules above, and never send emails or approve anything; supplier emails stay in the main conversation, where the engineer approves each one. On claude.ai the skill works without them.

| Subagent | Task | Tools |
|---|---|---|
| [`boq-validator`](.claude/agents/boq-validator.md) | Read and screen the BOQ; research unknown units | Read, Grep, Glob, Bash, Write, WebSearch, WebFetch |
| [`drawing-takeoff`](.claude/agents/drawing-takeoff.md) | DXF/IFC takeoff, including duct area, thickness and mass | Read, Grep, Glob, Bash, Write |
| [`quote-analyst`](.claude/agents/quote-analyst.md) | Normalize and compare quotations (TBE/CBE), tax and freight | Read, Grep, Glob, Bash, Write, WebSearch, WebFetch |
| [`submittal-builder`](.claude/agents/submittal-builder.md) | Material submittal and prequalification packages | Read, Grep, Glob, Bash, Write |
| [`estimate-reviewer`](.claude/agents/estimate-reviewer.md) | Independent commercial review: sources, assumptions, double counting, cost completeness | Read, Grep, Glob |
| [`research-agent`](.claude/agents/research-agent.md) | Find and verify facts from primary sources (units, datasheets, standards editions, tax, freight, public prices) | Read, Grep, Glob, WebSearch, WebFetch |
| [`engineering-reviewer`](.claude/agents/engineering-reviewer.md) | Independent engineering check: units, methods, duct chain, hydraulics, recalculation of samples | Read, Grep, Glob, Bash |
| [`code-reviewer`](.claude/agents/code-reviewer.md) | Review repository changes against CLAUDE.md, testing and security rules; run the suites | Read, Grep, Glob, Bash |

The v1.10.7 ZIP under [`imports/`](imports/) is a historical source-package archive, **not a missing source tree** and not the active version. The active files are the unpacked, subsequently maintained root-level source. Do not replace v1.13.0 with the older v1.10.7 archive. See [Source Tree Manifest](docs/SOURCE_TREE_MANIFEST.md) for the verified inventory and version distinction.

## Drawing readers

The existing `scripts/dxf_takeoff.py` remains the legacy layer-mapped DXF takeoff tool. `scripts/drawing_reader.py` provides DXF ASCII/Binary intake through ezdxf and IFC authored-quantity inventory through IfcOpenShell. PDF is not an accepted drawing input and must be rejected for drawing extraction or takeoff. DWG, RVT and DGN require vendor-supported conversion; no native reader is claimed.

See [drawing format support and safety contract](docs/DRAWING_FORMAT_SUPPORT.md). A successful parse is not an approved BOQ takeoff.

## Duct measurement

`scripts/duct_area.py` calculates developed surface area from duct perimeter × centerline length for supported straight duct segments. `scripts/duct_mass.py` calculates theoretical sheet-metal mass only when approved material specifications and an approved SMACNA gauge lookup are supplied. The lookup templates are intentionally not populated with guessed standard values.

Duct sizes can also come from the drawing's own size labels: set `size_source=text_labels`, `label_layer` and `label_max_distance_mm` in the duct mapping. Each centerline takes the nearest `800x500` / `Ø400` label within that distance — TEXT/MTEXT, the arrowhead of a MLEADER or LEADER, or a size attribute of a tag block (block-content leaders without text are reported, not read); results are grouped per size (`ITEM@800x500`), and centerlines with no label or with conflicting nearby labels are reported as `ITEM@UNSIZED` without area. Duct fitting blocks are reported as separate `ITEM@FIT:<block>` rows with their count; their area is calculated only from an approved table passed with `--fittings` (format in `templates/duct_fittings_template.csv`).

Since v1.13.0: set `label_system` (SA/RA/EA/FA/OA/TA) in the duct mapping so that size labels of other air systems are ignored; parallel lines spaced at a duct dimension written on the drawing are held as a possible double-line drawing; diffuser linework inside closed outlines is excluded and disclosed. Plan length rows from `dxf_takeoff.py` state that vertical runs are not included; add them with `--risers` and an approved schedule (`templates/vertical_run_schedule_template.csv`). IFC pipe/duct lengths from Revit property sets are used only when they match the segment geometry. See [`releases/v1.13.0/CHANGELOG.md`](releases/v1.13.0/CHANGELOG.md).

Duct size tags in layer names must be millimetres with 3–4 digits (`D-800x500`, `D-500`, `DUCT-Ø450`); anything else, including inch sizes, is given explicitly in the mapping (`width_mm`, `height_mm`, `diameter_mm`). A layer whose geometry looks like a duct drawn by its two edges (parallel overlapping lines offset by a duct dimension) is held instead of measured, unless the mapping declares `duct_representation=centerline`.

`dxf_takeoff.py` reads UTF-8 DXF and honours `$DWGCODEPAGE` (for example `ANSI_1256` for Arabic); other encodings are rejected unless confirmed with `--encoding`. Area takeoff is gross plan area: nested closed polylines are flagged, never subtracted, and a layer mapped to more than one item with the same measure is held.

## Commercial comparison

`build_workbook.py` ranks a supplier offer `LOWEST` only when all price, tax, freight and compliance evidence gates pass. Because real quotations often lack some evidence early on, v1.11.0 adds a separate preliminary tier: `preliminary_flag_not_for_award` in the *Commercial Comparison* sheet marks the lowest offer that has numeric quantity/rate/tax/freight, a known unit, `Comply` and a matching quantity, even when source evidence is incomplete. It is labelled *not for award*; the strict `LOWEST` flag is unchanged.

## Contribution and validation

See [repository layout](docs/REPOSITORY_LAYOUT.md) and [contribution workflow](CONTRIBUTING.md).

GitHub Actions runs the regression suites and the multi-format reader tests. Passing automated tests does not certify general engineering correctness, drawing completeness, source authenticity, or code compliance.
