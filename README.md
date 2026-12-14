# SUNAH Project Estimator AI

**Current skill release:** v1.10.8

A traceable MEP estimating and procurement skill for BOQ validation, DXF quantity takeoff, drawing-to-BOQ reconciliation, supplier quotation review, commercial comparison, material submittals, and estimate reporting.

## Repository source of truth

The editable source tree is present in this repository:
- `SKILL.md` — skill instructions and release metadata.
- `scripts/` — deterministic Python processing and validation.
- `tests/` — regression, adversarial and integration tests.
- `references/`, `templates/`, `examples/`, and `docs/` — supporting engineering material.

The historical v1.10.7 package archive is retained under `imports/` as an import artifact. It is not the active source tree. Edit the unpacked files, not the ZIP.

## Drawing readers

The existing `scripts/dxf_takeoff.py` remains the legacy layer-mapped DXF takeoff tool. A separate multi-format intake adapter is being developed in `scripts/drawing_reader.py` on the `feature/multiformat-drawing-reader` branch. It adds DXF ASCII/Binary intake through ezdxf, PDF vector-path extraction through PyMuPDF with explicit calibration, and IFC authored-quantity inventory through IfcOpenShell. DWG, RVT and DGN require vendor-supported conversion; scanned PDF OCR is not claimed.

See [drawing format support and safety contract](docs/DRAWING_FORMAT_SUPPORT.md). A successful parse is not an approved BOQ takeoff.

## Contribution and validation

See [repository layout](docs/REPOSITORY_LAYOUT.md) and [contribution workflow](CONTRIBUTING.md).

GitHub Actions runs the established regression suites plus the multi-format reader tests on feature branches and pull requests. Passing automated tests does not certify general engineering correctness, drawing completeness, source authenticity, or code compliance.
