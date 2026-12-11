# Grok Engineering Simulation — v1.7.2

This folder contains the exact artefacts produced during the independent validation of SUNAH Project Estimator AI on the **Grok** model (December 2026).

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
| `mapping.csv` | Engineer-approved layer → item mapping used for takeoff |
| `boq.csv` | Six-item sample BOQ (column `qty` as required by `reconcile.py`) |
| `takeoff.csv` | Output of `dxf_takeoff.py takeoff` |
| `reconciliation.csv` | Output of `reconcile.py` |
| `quotation_lines.csv` | Seven fictional supplier lines (correct column schema for `build_workbook.py`) |
| `estimate_workbook.xlsx` | Generated comparison workbook (6 sheets, live formulas) |

## Key observed behaviours (correct)

- Duplicate line geometry skipped and reported.
- Variance denominator = BOQ quantity.
- Unit mismatches never compared numerically.
- Non-`Comply` offers logged in Exceptions and never ranked as equivalent.
- Mixed currencies logged; no silent conversion performed.
- All 33 automated tests in `tests/run_tests.py` passed in the same environment.

## How to re-run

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
