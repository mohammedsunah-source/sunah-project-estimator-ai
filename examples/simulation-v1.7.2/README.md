# Grok Engineering Simulation — v1.7.2

This folder contains the artefacts produced during the independent validation of SUNAH Project Estimator AI v1.7.2 on the **Grok** model (December 2026).

> **Historical outputs.** `takeoff.csv`, `reconciliation.csv` and `estimate_workbook.xlsx` were produced by v1.7.2 and later annotated; they are **not** what the current scripts produce. Re-running gives the same pipe/FCU/drainage quantities (102 m, 78 m, 12 nr, 48 m), but row statuses, the rejected duct row and the workbook layout (current schema: 38 quotation columns, an *Assumptions & Evidence* sheet) differ. Evidence paths in the stored CSVs (`inputs/sample.dxf`) refer to the original working folder; the DXF is `sample.dxf` in this folder. `tests/test_examples_reproducible.py` re-runs this folder in CI.

## What was tested

1. ASCII DXF inspection and unit detection (`$INSUNITS = mm`)
2. Layer-mapped quantity takeoff with duplicate-entity skipping
3. Drawing-to-BOQ reconciliation (variance formula, tolerance screen, unit mismatch, missing items)
4. Quotation line ingestion and multi-sheet workbook generation with live Excel formulas
5. Automatic exception logging for mixed currencies and technically non-compliant (`Deviation`) offers
6. Application of the nine-section estimate report structure and Measured / Assumed / Pending classification rules

## Files

| File | Purpose |
|------|---------|
| `sample.dxf` | Minimal but realistic ASCII DXF (mm) with pipes, duct polyline, FCU blocks and drainage |
| `mapping.csv` | Illustrative layer → item mapping (carries no approval metadata, so current takeoff rows are *Unverified mapping — review*; row DCT-014 is rejected by the area-semantics gate) |
| `boq.csv` | Six-item sample BOQ (column `qty` as required by `reconcile.py`) |
| `takeoff.csv` | Historical output of `dxf_takeoff.py takeoff` (annotated) |
| `reconciliation.csv` | Historical output of `reconcile.py` (annotated) |
| `quotation_lines.csv` | Seven fictional supplier lines (correct column schema for `build_workbook.py`) |
| `estimate_workbook.xlsx` | Historical v1.7.2 comparison workbook (older column schema) |

## Key observed behaviours (correct)

- Duplicate line geometry skipped and reported.
- Variance denominator = BOQ quantity.
- Unit mismatches never compared numerically.
- Non-`Comply` offers logged in Exceptions and never ranked as equivalent.
- Mixed currencies logged; no silent conversion performed.
- All 33 automated tests in `tests/run_tests.py` passed in the same environment.

## How to re-run

With the current scripts the takeoff step writes all rows, rejects DCT-014 on its own row
(polygon area is not developed duct area) and exits with code 2 to signal that rejection.

```bash
python3 -I scripts/dxf_takeoff.py inspect examples/simulation-v1.7.2/sample.dxf
python3 -I scripts/dxf_takeoff.py takeoff examples/simulation-v1.7.2/sample.dxf \
  examples/simulation-v1.7.2/mapping.csv -o /tmp/takeoff.csv
python3 -I scripts/reconcile.py examples/simulation-v1.7.2/boq.csv /tmp/takeoff.csv \
  -o /tmp/recon.csv --tolerance 5
python3 -I scripts/build_workbook.py examples/simulation-v1.7.2/quotation_lines.csv \
  -o /tmp/workbook.xlsx --reconciliation /tmp/recon.csv
```

These files are training/validation artefacts only. All quantities, rates and supplier names are fictional.
