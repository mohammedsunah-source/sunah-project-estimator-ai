# Synthetic villa MEP regression benchmark

This is a deliberately synthetic DXF/BOQ fixture, not an issued construction drawing, a real project, or a supplier quotation. It contains:
- 300 m of pipe centerline geometry across nine mapped MEP pipe items.
- Nine closed rectangular DXF polylines whose geometric areas total 1,120 m².
- BOQ duct descriptions that request developed sheet-metal area.

**Important measurement boundary:** the 1,120 m² of DXF polygon area is not accepted as duct developed sheet area. A closed polygon's plan area cannot substantiate duct sheet-metal area. The reconciliation gate must reject these rows until developed area is supported by duct perimeter × centerline length, with fittings and transitions separately addressed.

`duct_area.py` does not measure these duct layers either: they hold closed outlines only, and a closed outline's perimeter is not a duct centerline length (earlier versions used the perimeter, roughly doubling the area). The duct rows stay unmeasured until centerline geometry is supplied. `tests/test_examples_reproducible.py` re-runs this fixture in CI.

The committed `takeoff.csv` and `reconciliation.csv` are retained as historical outputs. They are not current approved quantities; the historical pipe mappings are marked mapping-dependent and the historical duct reconciliation is superseded by the evidence-gate regression.

## Re-run the benchmark

The CI test `tests/test_reconciliation_evidence_gate.py`:
1. Runs the current legacy DXF takeoff against this fixture using temporary, explicitly test-only mapping approval metadata.
2. Verifies that the nine pipe items total 300 m.
3. Runs BOQ reconciliation.
4. Requires the pipe rows to pass the tolerance screen and the duct rows to be rejected as a measurement-semantics mismatch, with no drawing quantity or variance carried forward.

The test-only approval metadata is generated in a temporary directory and is never represented as a real engineer's approval or written back to this fixture.

All geometry, BOQ values, vendor labels, and commercial data in the repository's example fixtures are synthetic. They must not be treated as a real estimate, issued drawing, supplier offer, or contractual record.
