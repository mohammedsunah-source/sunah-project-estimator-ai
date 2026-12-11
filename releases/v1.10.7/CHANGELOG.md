# SUNAH Project Estimator AI v1.10.7

## Hallucination hardening

- `dxf_takeoff.py` validates measurement units against `length`, `area`, and `count`; unsupported or dimensionally incompatible units fail closed.
- Area takeoff requires `measurement_semantics=plan_polygon_area`. Duct-related area rows (including DCT item codes, duct-like layers, sheet-metal and unfolded-panel notes) are rejected. The parser does not calculate developed duct surface area.
- Free-text confidence claims such as `100% verified` are rejected. Confidence is restricted to `low`, `medium`, or `high`.
- A mapping is only labelled as reviewed when `mapping_approved_by`, ISO `mapping_approved_at`, and `mapping_revision` are supplied. This is an auditable declaration, not independent identity authentication.
- Added permanent regression coverage for forged confidence, disguised duct-area mapping, dimensional unit mismatch, and unapproved mapping status.
- Historical sample takeoff rows that mislabeled duct plan polygons as developed sheet-metal area are explicitly invalidated.

## Mapping CSV columns

Required: `layer,item_id,measure,unit`.

Optional: `confidence,note,measurement_semantics,mapping_approved_by,mapping_approved_at,mapping_revision`.

For area, `measurement_semantics` must be exactly `plan_polygon_area`. For length, use `centerline_length` or `developed_centerline_length` where applicable. Confidence values: `low`, `medium`, `high`. Approval date format: `YYYY-MM-DD`.

## Important limitation

The script cannot authenticate the identity of the approver or the source drawing. Approval fields are auditable declarations only. All mapped quantities remain subject to engineer review and source-drawing verification.
