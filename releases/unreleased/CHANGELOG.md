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

## Second review round (realistic inputs) — `tests/test_review_round2.py`, `tests/test_examples_reproducible.py`

### Duct developed area (`scripts/duct_area.py`)
- Closed polylines were measured as if their perimeter were a centerline. In the villa example
  a 100 × 2.6 m closed rectangle on layer `D-800x500` became a 205.2 m run (533.5 m² instead
  of 260 m²). Closed outlines are now excluded and disclosed; a layer with outlines only is
  `Unmeasured`, a mixed layer is `Partial — review` (and never reaches `duct_mass.py`).

### BOQ screening (`scripts/boq_validate.py`)
- Multi-level BOQs no longer produce false "Total arithmetic" errors: a subtotal is accepted
  when it equals the line amounts since any earlier total row (sub-section totals followed by a
  section total). A grand total must still equal all line amounts.
- Arabic grand-total phrases (`المجموع الكلي`, `المجموع العام`, `الإجمالي الكلي`, ...) are
  recognised as grand totals.
- A row with an item ID whose description starts with "Total" (e.g. "Total station survey")
  is screened as a line item (INFO note) instead of being swallowed as a subtotal.

### DXF takeoff (`scripts/dxf_takeoff.py`)
- One invalid mapping row no longer discards the whole takeoff. Each invalid row is written as
  `Rejected — invalid mapping row` with its reason; valid rows are measured; the command still
  prints every error and exits with code 2.

### Reconciliation (`scripts/reconcile.py`)
- An item drawn on several layers (e.g. one per floor) is summed when every row is accepted,
  numeric, non-negative, in one canonical unit with one measure/semantics, and from distinct
  layers. The action text names the summed layers. Otherwise "Multiple takeoff rows" is kept,
  now with the specific reason.

### Drawing intake (`scripts/drawing_reader.py`)
- Annotation is counted under `coverage.annotation`, not as extracted geometry; the extraction
  ratio is over measurable entities (a drawing that was 82 % text reported 100 %).
- Fixed reader limitations moved to `limitations`; `warnings` now holds file-specific findings
  (e.g. INSERT blocks present), so `complete` is reachable.
- CIRCLE is reported as a count with its radius (as in `dxf_takeoff.py`), not as a circumference
  length.

### Commercial workbook (`scripts/build_workbook.py`)
- A blocker message contained `;`, the separator of the blocker list, splitting one reason
  into two in reports.

### Examples
- New CI test re-runs both examples with the current scripts. The simulation README no longer
  calls its stored files the exact current outputs or the mapping "engineer-approved"; it states
  what is historical and what reproduces. The villa README records why its duct layers stay
  unmeasured.

## Validation (local, this branch)
- All existing suites pass unchanged, including the legacy hostile harness and the
  20,000-offer stress test.
- New `tests/test_critique_fixes.py`: 29/29 passed (18 of its checks fail against the
  previous code, confirming they detect the original defects).
- Second round: `tests/test_review_round2.py` 21/21 and `tests/test_examples_reproducible.py`
  11/11 passed; against the previous code they fail (12 failed checks, and both scripts stop
  on missing output files or report fields).
- Example projects (villa, simulation v1.7.2, public CC0 fixture): first-round takeoff and
  reconciliation outputs are byte-identical before and after for the mapping rows the
  takeoff tool accepts.

## Known, not changed here
- Contiguous SMACNA lookup intervals that share a boundary (e.g. 0–750 and 750–1500) still
  return "ambiguous" at the shared value; transcribe non-overlapping intervals.
- `import-source.yml` still pushes directly to `main`; shared helpers (`num`, `safe_text`,
  INSUNITS table) are still duplicated across scripts.
- Passing tests do not certify engineering correctness or drawing completeness.
