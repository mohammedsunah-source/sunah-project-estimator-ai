# SUNAH Project Estimator AI — v1.12.0

Follow-up to the v1.11.0 assessment: real-drawing label coverage, Excel input, one-command runs, and one copy of shared helpers.
This is still a screening and estimating aid; every result needs engineer review before pricing, award or submission. It has not yet been validated on a real project drawing and BOQ.

## Duct size labels from leaders and tag blocks (`scripts/duct_area.py`)
- With `size_source=text_labels`, sizes are now also read from:
  - MLEADER text — positioned at each leader **arrowhead** (the point the label refers to), not at the text, which usually sits away from the duct;
  - LEADER with an MTEXT annotation — at the leader's first vertex;
  - size attributes (ATTRIB) of tag blocks — at the block insertion point. Such a tag block on the duct layer is treated as a label, not counted as a fitting.
- MLEADERs with block content and no text are counted and disclosed in the evidence; their runs stay `UNSIZED`.
- The evidence lists how many labels of each kind were read.

## MULTILEADER is annotation (`dxf_takeoff.py`, `drawing_reader.py`)
- The DXF entity name is `MULTILEADER`; only `MLEADER` was listed as annotation, so a leader on a measured layer was counted as unsupported geometry and turned the row `Partial`. Fixed in both readers.

## Excel input (`scripts/common.py`)
- `boq_validate.py` (with `--sheet`), `reconcile.py` and `build_workbook.py` read `.xlsx` as well as CSV.
- Header row = first of the leading non-empty rows with the most filled cells; skipped title rows, merged ranges and the sheet used are reported.
- Formula cells without a stored result are refused (they would otherwise read as blank); legacy `.xls` is refused.

## One command (`scripts/run_estimate.py`)
- Runs BOQ screening, drawing inventory, layer takeoff, duct area, duct mass, reconciliation and the commercial workbook — each existing script unchanged as a separate process, and only where its inputs are given.
- An `.xlsx` BOQ is converted once to `00_boq_from_excel.csv` so every step reads the same table.
- Writes `run_summary.md` (per-step result, status counts, messages) and `run_manifest.json` (input SHA-256, commands, exit codes).
- Refuses PDF drawings, inconsistent option sets and non-empty output folders (unless `--overwrite`). Exit code 2 when any step reports rejections; later independent steps still run.
- If ezdxf cannot read a DXF (e.g. missing subclass markers from non-AutoCAD exporters), the layer inventory falls back to the takeoff parser and the summary says so.

## Shared helpers
- Strict number parsing, CSV/Excel table reading and formula-injection neutralization now have one implementation in `scripts/common.py` instead of copies in five scripts. Outputs were compared before and after on the examples and on hostile inputs (`=cmd`, `-x`, `@a`, `1,5`): identical.

## Tests
- New `tests/test_release_v1120.py` (31 checks), added to CI. All earlier suites pass unchanged.
