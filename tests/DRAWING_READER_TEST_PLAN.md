# Multi-format drawing reader test plan

The focused suite is run with:

```bash
python -m unittest tests/test_drawing_reader.py
```

Coverage includes format routing, binary DXF signature detection, PDF signature detection, unknown-format rejection, invalid PDF calibration, and safe conversion-required behavior for DWG/RVT/DGN.

Adapter integration fixtures should be added for each dependency and format:
- ASCII and binary DXF with LINE/ARC/CIRCLE, straight and bulged polylines, INSERT arrays, paper space, unknown units and malformed entities.
- Vector PDF with calibrated and uncalibrated sheets, cubic paths, embedded raster pages and no-vector pages.
- IFC with SI and non-SI project units, authored length/area/volume/count quantities, missing quantity sets, multiple storeys and malformed models.

Do not assert that a parser test certifies engineering accuracy. Golden quantities must be independently calculated and reviewed by an engineer.
