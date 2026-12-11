# DXF Extraction and Drawing Integrity

## Objective
Extract drawing information without silently losing entities, geometry, metadata, or traceability.

## Required handling
- Preserve the source DXF unchanged; process a copy or in-memory representation.
- Inventory layers, entity types, blocks, inserts, attributes, dimensions, polylines, hatches, text, xrefs, and units before takeoff.
- Preserve block definitions and INSERT references. Account for nested blocks, insertion points, rotation, non-uniform scale, and transforms.
- Retain entity handles/identifiers, layer names, block names, source file, and relevant geometry in extraction records.
- Detect duplicate or overlapping geometry, but never delete or merge it automatically.
- Do not infer missing geometry from visual appearance alone.
- Identify model space vs paper space and avoid double-counting viewport or annotation geometry.
- Respect drawing units and coordinate systems. If units or scale are ambiguous, flag the result and request confirmation rather than silently assuming.
- Record unsupported, malformed, ignored, or unclassified entities with type, handle when available, layer, and reason.
- Report extraction coverage: total entities inspected, supported, extracted, skipped, failed, and flagged.

## Geometry and area checks
- Validate closed boundaries before calculating enclosed areas.
- Detect open polylines, self-intersections, duplicate vertices, zero-length segments, invalid arcs, and non-planar or degenerate geometry.
- Distinguish gross area, net area, openings, voids, and excluded/unconditioned areas.
- Avoid counting nested or overlapping boundaries twice.
- State the area unit and conversion method; preserve source units.
- Compare extracted room areas with schedules or user-provided values and report variances.

## Output and audit trail
Each extracted item should include source file, entity handle, layer, entity/block type, geometry or measured properties, unit basis, extraction status, confidence/validation flags, and any transformation applied.

## Failure policy
Partial extraction must be labeled partial. Never report a complete takeoff if entities were unsupported, skipped, or failed without disclosure. Add a regression fixture for each fixed parser defect.
