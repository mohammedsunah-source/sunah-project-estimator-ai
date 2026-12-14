# SUNAH Project Estimator AI — unreleased (branch `fix/critique-findings`)

Fixes for defects found in a methodical review. Each item was reproduced before the fix and
has a regression check in `tests/test_critique_fixes.py`. The version number in `SKILL.md`
is intentionally unchanged; assign a release number when this branch is merged.

## Commercial workbook (`scripts/build_workbook.py`)
- `estimated_delivered_cost` formula had an unbalanced parenthesis and evaluated to `#VALUE!`
  on every line. It now evaluates extended amount + tax + freight for estimate-basis freight
  (requires numeric tax %, as before).
- `safe_text` stripped the characters `\`, `t`, `r`, `n` instead of tab/CR/LF before the
  formula-prefix test (an escaped string literal). Text such as `n-hexane` is no longer altered.

## Reconciliation (`scripts/reconcile.py`)
- Item IDs are trimmed of surrounding whitespace before matching; `"P-01 "` no longer yields
  both a false "drawing omission" and a false "missing BOQ item". Case is still significant.
- Takeoff rows whose status contains "Hold" are not accepted for comparison.

## DXF takeoff (`scripts/dxf_takeoff.py`)
- Text decoding no longer replaces undecodable bytes. UTF-8 is tried first, then the declared
  `$DWGCODEPAGE` (e.g. `ANSI_1256`). Otherwise the file is rejected with a request to confirm
  the encoding via `--encoding`. Previously Arabic layer names became `U+FFFD` strings and two
  different layers of equal length could merge into one quantity.
- Closed polylines lying inside another closed polyline on the same layer are reported
  (`nested_closed_polylines` in `inspect`; `Partial — review` for area rows). Areas are still
  the gross sum; nothing is subtracted automatically. The docstring no longer says "net".
- A layer mapped to more than one item with the same measure is held with no quantity
  (previously each item received the full layer quantity). Different measures on one layer
  (e.g. length and count) remain allowed.

## Duct developed area (`scripts/duct_area.py`)
- Size tags: rectangular tags in layer names require a `D`/`DUCT` prefix and 3–4 digit mm
  values; round sizes require `Ø`/`DIA` or a whole layer name like `D-500`.
  `M-DUCT-2024` is no longer read as Ø2024 mm and `D-24x12` is no longer read as 24×12 mm.
  `HVAC-D-500` (no marker, not a whole-name tag) is no longer read as round; give the size in
  the mapping. Sizes under 100 mm or in other units must be given explicitly in the mapping.
- Double-line detection: parallel, overlapping straight segments separated by a duct dimension
  (±5 %) put the row on `Hold — possible double-line duct drawing`, with no quantity, so duct
  edges are not summed as twice the centerline length. An engineer may declare
  `duct_representation=centerline` in the mapping; the declaration is reported in the evidence.
  Held rows never reach `duct_mass.py`.

## Validation (local, this branch)
- All existing suites pass unchanged, including the legacy hostile harness and the
  20,000-offer stress test.
- New `tests/test_critique_fixes.py`: 29/29 passed (18 of its checks fail against the
  previous code, confirming they detect the original defects).
- Example projects (villa, simulation v1.7.2, public CC0 fixture): takeoff and
  reconciliation outputs are byte-identical before and after for the mapping rows the
  takeoff tool accepts.

## Known, not changed here
- The example `mapping.csv` files contain duct `area` rows that `dxf_takeoff.py` rejects
  (they are intended for `duct_area.py`); running the whole mapping through the takeoff
  tool fails before and after this change.
- Contiguous SMACNA lookup intervals that share a boundary (e.g. 0–750 and 750–1500) still
  return "ambiguous" at the shared value; transcribe non-overlapping intervals.
- `import-source.yml` still pushes directly to `main`; shared helpers (`num`, `safe_text`,
  INSUNITS table) are still duplicated across scripts.
- Passing tests do not certify engineering correctness or drawing completeness.
