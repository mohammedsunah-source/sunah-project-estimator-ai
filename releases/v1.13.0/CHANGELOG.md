# SUNAH Project Estimator AI — v1.13.0

Fixes for five defects found by a pre-release test on publicly available MEP drawings and models (a two-floor office HVAC DXF, plumbing/HVAC DXF samples, the Revit MEP 2011 "Duplex" IFC and buildingSMART HVAC test models). The public files are not committed (licence unknown); every failure mode is reproduced by a synthetic fixture in `tests/test_release_v1130.py`.
This is still a screening and estimating aid; every result needs engineer review before pricing, award or submission.

## 1. Air-system tags on size labels (`duct_area.py`)
- Defect: a supply-duct layer took the size from a nearby return-air label (`500x300 RA`) and reported it as `Calculated`.
- New mapping column `label_system` (`SA`, `RA`, `EA`, `FA`, `OA`, `TA`). Labels tagged with another system are ignored and counted in the evidence; untagged labels are still used. Words such as `SAND` or `FAN COIL` are not read as tags; fused forms such as `SARISER` are.
- Without `label_system`, when labels of more than one system are on the label layer, sized rows are held with no quantity: `Hold — size labels of several air systems on the label layer; set label_system in the mapping`.
- An unknown `label_system` value is rejected.

## 2. Double-line screen independent of the chosen label (`duct_area.py`)
- Defect: duct edges drawn 400 mm apart with a wrong `500x300` label between them passed the double-line check (which only looked at the label's own dimensions) and doubled the length.
- Parallel lines at a spacing equal to any duct dimension written on the label layer, or closer than the labelled duct allows, now hold the row (`Hold — possible double-line duct drawing; centerline not confirmed`) unless the mapping declares `duct_representation=centerline`. Separate parallel ducts at larger spacing are unaffected.

## 3. Symbol linework inside closed outlines (`duct_area.py`)
- Defect: diffuser crosses (lines inside a square on the duct layer) were added to the duct length.
- Open lines lying wholly inside a closed outline on the same layer are excluded as symbol linework and disclosed; closed outlines are disclosed in label mode too, and the row becomes `Partial — review`.

## 4. Plan takeoff and vertical runs (`dxf_takeoff.py`, `reconcile.py`, `run_estimate.py`)
- Defect: plan length silently omitted risers and drops (39 % of pipe length on the Duplex model), and vertical-only items appeared as missing layers.
- Every length row now states that runs not drawn in the plan are not included.
- New `--risers` option takes an approved vertical-run schedule (`templates/vertical_run_schedule_template.csv`: `item_id,length_m,source,approval_status,approved_by,approved_at`). Approved rows are added to mapped length items; unapproved rows are `Unverified` and not summed; unmapped items and invalid lengths are rejected (exit code 2).
- Reconciliation: status `Mapped layer not in drawing` (was `Layer not found`) with guidance; a plan shortfall carries the note that vertical runs are not included; items drawn only in the schedule reconcile from it.

## 5. IFC property-set lengths verified against geometry (`drawing_reader.py`)
- Defect: from a Revit IFC without quantity sets only space quantities were read; pipe and duct lengths existed only in Revit property sets.
- For flow segments without quantity sets, a property-set `Length` is used only when it matches the segment's own geometric extent (±5 mm or ±2 %); status `pset_length_geometry_verified_review_required`. Mismatches are rejected (`pset_length_rejected_geometry_mismatch`), segments without geometry stay unverified.
- Diameters and widths are not read as numbers (in the Duplex model they were stored in feet); the `Size` property is kept as text only.

## Tests
- New `tests/test_release_v1130.py` (26 checks), added to CI. All earlier suites pass unchanged.
