# SUNAH Project Estimator AI — v1.11.0

Release built from two methodical review rounds (fixes below) plus the features needed for routine internal use.
This is a screening and estimating aid: every quantity, rate and ranking still requires engineer review before it is used for pricing, award or submission.

## New in v1.11.0

### Duct size from drawing text labels (`scripts/duct_area.py`)
- Mapping columns `size_source=text_labels`, `label_layer`, `label_max_distance_mm`. Each straight duct entity is sized by the nearest TEXT/MTEXT size label (`800x500`, `Ø400`, `%%c400`) on the label layer within the stated distance. MTEXT formatting codes are stripped.
- `label_max_distance_mm` has no default: missing or non-positive values reject the row.
- Results are grouped per size as `ITEM@800x500` with status `Calculated from text label — engineer review required`.
- Entities with no label in range, or with two different sizes at the same distance, go to `ITEM@UNSIZED` (length reported, no area). Labels not near any centerline are counted in the evidence.
- `scripts/duct_mass.py` accepts these rows as a measured basis.

### Duct fittings (`scripts/duct_area.py --fittings`)
- Block references (INSERT) on a duct layer are reported as separate rows `ITEM@FIT:<block>` with their count. They were previously only a warning.
- With an approved fittings table (`templates/duct_fittings_template.csv`: `block_name,size,area_m2_each,source,approval_status`), area = count × area per fitting. A size-specific row takes precedence over `*`. Unapproved, ambiguous or missing rows give no quantity (`Pending`). The template ships empty: no fitting areas are invented.

### Preliminary commercial comparison (`scripts/build_workbook.py`)
- `Quotation Lines` gains `preliminary_eligibility` and `preliminary_blockers`. An offer is preliminary-eligible when it has a numeric quantity and rate, a currency, a known unit, tax 0–100 %, numeric non-negative freight, `Comply`, supplier and BOQ reference, and quantity consistent with the BOQ; source-evidence fields may still be incomplete.
- `Commercial Comparison` gains `preliminary_basis` and `preliminary_flag_not_for_award`, which marks the lowest preliminary-eligible offer as `LOWEST (preliminary - evidence incomplete, not for award)`. The strict `LOWEST` flag and its evidence gates are unchanged. Existing column letters are unchanged.

### Packaging
- `requirements.txt` and a README quick start.
- Version 1.11.0 in `SKILL.md`, README and CI.
- The source-import workflow no longer pushes to `main`; it pushes an `import/v<version>-<run>` branch for review.
- `tests/test_critique_fixes.py` again recalculates the delivered-cost formula in LibreOffice (77.5).
- New suite `tests/test_release_v1110.py` (22 checks) in CI.

## Fixes from review rounds 1 and 2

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
