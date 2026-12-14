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

## Validation boundary
Automated regression checks validate the specified failure cases only. Passing tests do not certify engineering correctness, drawing completeness, or compliance with project specifications. The known limitations of the underlying DXF reader and approved SMACNA lookup remain in force.
