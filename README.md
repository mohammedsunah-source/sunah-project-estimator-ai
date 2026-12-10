# SUNAH Project Estimator AI — Claude Skill v1.7.1

A Claude-only, instruction-led MEP estimating and procurement Skill for BOQ review, drawing/schedule takeoff, reconciliation, cost build-up, supplier quotation analysis, TBE/CBE, RFQ preparation and estimate reporting.

**Skill metadata version:** 1.7.1

## Install in Claude

1. Download the ZIP package.
2. In Claude, open **Customize / Skills** (labels may vary by client/version).
3. Add/upload the ZIP, or upload the `sunah-project-estimator-ai` folder if the interface requests an extracted folder.
4. Enable the Skill for the conversation.
5. For email operations, separately connect Gmail and/or Microsoft Outlook in Claude integrations/settings and grant the permissions Claude requests.

## Vendor prequalification and material approvals

The Skill inventories every material/equipment item in scope, gathers supplier/company qualification evidence and item-specific technical documents, fills the user's official templates, creates compliance matrices and a revision/status tracker, and hands draft packages to the engineer. If no official forms are uploaded, the bundled templates are working drafts only. Consultant approval and procurement release are never assumed.

## Two-stage quotation and supplier workflow

First, select the pricing source: (1) user-uploaded quotations, (2) public market/catalogue sources, (3) formal supplier contact, or (4) public sources plus supplier contact. Only if supplier contact is selected does the Skill ask how to identify suppliers: web search, user-provided supplier list, or both. These are separate decisions.

## Example prompts

**Start a project**

> Review the uploaded MEP tender package. Build a document register, validate the BOQ, identify missing information, and prepare a first-pass estimate. Keep all assumptions in one register and do not stop for non-critical clarifications. Project: [name], location: [city/country], currency: [currency], purpose: [budget/tender/control].

**Reconcile drawings and BOQ**

> Reconcile the uploaded HVAC and plumbing drawings against the BOQ. Preserve original BOQ item IDs, descriptions, units and quantities. Report measured quantities, unit mismatches, potential missing BOQ items and evidence references.

**Review supplier quotations**

> Compare the attached supplier quotations. Normalize currency, VAT, freight, delivery basis, units and quantities. Prepare separate TBE and CBE tables. Do not rank technically non-compliant offers as equivalent.

**Prepare procurement RFQs**

> Use supplier contact as the pricing source. Find suppliers for the listed MEP items using web search, prepare an RFQ batch and show recipients and full messages for my approval before sending.

**Prepare vendor prequalification and material submittals**

> From the BOQ, specifications, drawings and schedules, build a complete material approval register. Use my uploaded consultant/vendor templates exactly. Request missing prequalification and product documents from suppliers, prepare a separate technical compliance matrix and submittal package for each material, and give me a consolidated tracker and draft packages for engineer review. Do not invent certificates, signatures or approvals.

**Create an estimate report**

> Produce the estimate using the nine-section SUNAH report template. Show each cost component separately, include an assumptions register, and identify all unpriced items and engineer decisions.

**Check a ductwork takeoff**

> Review the duct schedule and drawing takeoff. Show developed sheet area separately from theoretical sheet mass. Use only verified thickness and material density; flag any assumed values and do not apply a generic conversion factor.

## Package contents

- `SKILL.md` — operating instructions and governance.
- `references/estimating-methodology.md` — measurement, quantity, labour, pricing and TBE/CBE methodology.
- `references/email-monitoring-workflow.md` — mailbox prerequisites, scheduled/manual checks, checkpoints, reply matching, attachment handling and run reports.
- `templates/estimate-summary.md` — controlling nine-section report template.
- `templates/vendor-prequalification-checklist.md` — fallback vendor document checklist.
- `templates/material-submittal-cover.md` — fallback material submittal cover sheet.
- `templates/material-submittal-register.csv` — fallback material approval tracker.
- `templates/rfq-email-monitoring-register.csv` — supplier email/RFQ reply monitoring tracker.
- `scripts/` — DXF takeoff, reconciliation and workbook builder; `tests/run_tests.py` — regression tests.
- `examples/sample-boq-reconciliation.md` — illustrative complex reconciliation and quotation example.

## Important limitations

This is a Claude Skill, not a standalone app, backend, hosted service or independent email connector. It cannot enable integrations or grant permissions. Web search, Gmail/Outlook access, native IFC/Revit reading and XLSX generation depend on tools actually available in the user's Claude session. If a native model cannot be read, export its schedules/quantities to Excel/CSV or provide a readable IFC/PDF export. RFQ sending requires explicit approval for the displayed recipients and content. Public prices are indicative benchmarks, not formal quotations.

## Changelog

### v1.7.1
- Fixed: text/attribute/dimension/leader entities were reported as "unsupported" and wrongly marked block counts as `Partial — review`. They are now treated as annotation and ignored.
- Added `tests/test_autocad_style.py`: DXF laid out like a real AutoCAD export (BLOCKS/TABLES sections, handles, INSERT+ATTRIB+SEQEND, 3D coordinates). Block-definition geometry is confirmed not to be double counted.
- Added "Optional open-source tools" below (not required and not bundled).
- Still untested on real project drawings: public sample files could not be downloaded from the build environment.
- Added tested scripts: `scripts/dxf_takeoff.py` (ASCII DXF inspect/takeoff, no external dependency), `scripts/reconcile.py`, `scripts/build_workbook.py` (openpyxl).
- Added `tests/run_tests.py` (33 checks on fictional fixtures; hand-computed expectations; formulas recalculated with LibreOffice when available).
- Added basic electrical scope to `SKILL.md` (measurement rules still to be supplied by the project).
- Tested only on synthetic DXF files; real-world CAD exports (attributes, XREFs, arcs, 3D, DWG) have not been tested.
- Corrected the worked example: theoretical duct mass is 540.08 kg (86.0 × 0.0008 × 7,850), previously shown as 539.92 kg; clarified that the kg-based DCT-014 case is a hypothetical variant of the m² item.
- Resolved the conflict between "proceed with assumptions" and the pricing-source question: measured work is never held back; the question is asked when work reaches pricing, and an unanswered question yields a quantity-only draft with prices `Pending input`.
- Condensed duplicated approval and email-monitoring text in `SKILL.md` (single source: Section 6 and the monitoring reference).
- Added Arabic trigger keywords and a version field to the skill metadata.
- Removed UTF-8 BOM from the CSV templates.
- Consolidated this README (single changelog, no duplicate sections).

### v1.6.5
- Added an illustrative row to the RFQ monitoring register; material-submittal register keeps two illustrative rows.

### v1.6.4
- Supplier email monitoring workflow, checkpointing, deduplication and `templates/rfq-email-monitoring-register.csv`; clarified that a Skill cannot poll email or run in the background by itself.

### v1.6.3 – v1.6.1
- Vendor prequalification and material-submittal workflow with fallback templates; per-system cost build-up; nine-section report template; assumptions register; TBE/CBE and packaged-equipment checklist; measurement-standard guidance; schedule/IFC handling rules.

## Optional open-source tools (verify licence and suitability yourself)

- [ifc5d](https://pypi.org/project/ifc5d/0.7.10) (LGPLv3+): IFC quantity take-off/cost schedules to CSV/XLSX/ODS; requires `ifcopenshell`. Not bundled or tested here.
- [OpenConstructionERP](https://pypi.org/project/openconstructionerp/5.9.1/) (AGPL-3.0): BOQ/cost platform with a claimed regional cost database. Claims are the project's own and unverified; AGPL may not suit closed commercial use. Do not import its rates into estimates without engineer approval of the source.
- No open MEP unit-rate/productivity database, free Saudi Building Code text, or free electrical measurement standard was confirmed. Supply your own approved sources.

## Known gaps (not yet addressed)

- Electrical coverage is basic: no bundled electrical measurement rules.
- No bundled price/productivity library.
- DXF script untested on real project drawings; no arc/spline/hatch measurement, no DWG/binary DXF, no block explosion.
- No behavioural evals of the Skill's instructions (the tests cover the scripts only).

---

**Repository note:** This repository currently contains the README only. The ZIP package and its supporting files have not yet been uploaded.
