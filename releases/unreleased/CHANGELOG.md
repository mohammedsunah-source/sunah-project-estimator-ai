# SUNAH Project Estimator AI — unreleased (branch `fix/critique-findings-reviewed`)

Fixes for defects found in a methodical review. The version number in `SKILL.md` is intentionally unchanged; assign a release number after review and merge.

## Commercial workbook
- Correct the `estimated_delivered_cost` formula so its `AND` conditions are balanced and the result is extended amount + tax + freight when the estimate-basis freight is supported by a numeric tax percentage.
- Correct `safe_text` so it strips actual tab/CR/LF whitespace rather than the literal letters t/r/n/backslash.

## Reconciliation
- Trim surrounding whitespace from item IDs before matching; case remains significant.
- Reject takeoff rows whose status contains `Hold`.

## DXF takeoff
- Decode UTF-8 strictly, then honour declared `$DWGCODEPAGE` (including `ANSI_1256` for Arabic), with a confirmed `--encoding` override. Never silently replace undecodable bytes.
- Detect nested closed polylines on the same layer and mark area rows for review. Areas remain gross sums; inner areas are never automatically subtracted.
- Hold a layer mapped to multiple BOQ items using the same measurement type to prevent repeated assignment of one geometry quantity.

## Duct developed area
- Tighten layer size-tag parsing to avoid treating years, grid dimensions, and inch-like values as millimetres. Small or non-mm sizes require explicit mapping dimensions.
- Detect parallel overlapping segments separated by a duct dimension and hold possible double-line drawings unless the engineer explicitly declares `duct_representation=centerline`. The declaration is disclosed and is not independently verified.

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

### Round-2 validation (local and CI)
- `tests/test_review_round2.py` 21/21 and `tests/test_examples_reproducible.py` 11/11 pass;
  against the previous code they fail (12 failed checks, and both scripts stop on missing
  output files or report fields). All earlier suites pass unchanged.

## Validation boundary
Automated regression checks validate the specified failure cases only. Passing tests do not certify engineering correctness, drawing completeness, or compliance with project specifications. The known limitations of the underlying DXF reader and approved SMACNA lookup remain in force.
