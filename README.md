# SUNAH Project Estimator AI

**Current editable source version:** v1.10.9 (see the version field in [SKILL.md](SKILL.md)).

A traceable MEP estimating and procurement skill for BOQ validation, DXF quantity takeoff, drawing-to-BOQ reconciliation, supplier quotation review, commercial comparison, material submittals, and estimate reporting.

## Repository source of truth

The complete editable source tree is already present at the repository root:
- [`SKILL.md`](SKILL.md) — current skill instructions and version metadata.
- [`scripts/`](scripts/) — Python processing and validation engines, including DXF takeoff, drawing intake, BOQ reconciliation, duct developed-area calculation, and duct sheet-mass calculation.
- [`tests/`](tests/) — regression, adversarial, stress, and drawing-reader integration tests.
- [`references/`](references/), [`templates/`](templates/), [`examples/`](examples/), and [`docs/`](docs/) — engineering methods, input templates, fixtures, and repository documentation.

The v1.10.7 ZIP under [`imports/`](imports/) is a historical source-package archive, **not a missing source tree** and not the active version. The active files are the unpacked, subsequently maintained root-level source. Do not replace v1.10.9 with the older v1.10.7 archive. See [Source Tree Manifest](docs/SOURCE_TREE_MANIFEST.md) for the verified inventory and version distinction.

## Drawing readers

The existing `scripts/dxf_takeoff.py` remains the legacy layer-mapped DXF takeoff tool. `scripts/drawing_reader.py` provides DXF ASCII/Binary intake through ezdxf and IFC authored-quantity inventory through IfcOpenShell. PDF is not an accepted drawing input and must be rejected for drawing extraction or takeoff. DWG, RVT and DGN require vendor-supported conversion; no native reader is claimed.

See [drawing format support and safety contract](docs/DRAWING_FORMAT_SUPPORT.md). A successful parse is not an approved BOQ takeoff.

## Duct measurement

`scripts/duct_area.py` calculates developed surface area from duct perimeter × centerline length for supported straight duct segments. `scripts/duct_mass.py` calculates theoretical sheet-metal mass only when approved material specifications and an approved SMACNA gauge lookup are supplied. The lookup templates are intentionally not populated with guessed standard values.

Duct size tags in layer names must be millimetres with 3–4 digits (`D-800x500`, `D-500`, `DUCT-Ø450`); anything else, including inch sizes, is given explicitly in the mapping (`width_mm`, `height_mm`, `diameter_mm`). A layer whose geometry looks like a duct drawn by its two edges (parallel overlapping lines offset by a duct dimension) is held instead of measured, unless the mapping declares `duct_representation=centerline`.

`dxf_takeoff.py` reads UTF-8 DXF and honours `$DWGCODEPAGE` (for example `ANSI_1256` for Arabic); other encodings are rejected unless confirmed with `--encoding`. Area takeoff is gross plan area: nested closed polylines are flagged, never subtracted, and a layer mapped to more than one item with the same measure is held.

## Contribution and validation

See [repository layout](docs/REPOSITORY_LAYOUT.md) and [contribution workflow](CONTRIBUTING.md).

GitHub Actions runs the regression suites and the multi-format reader tests. Passing automated tests does not certify general engineering correctness, drawing completeness, source authenticity, or code compliance.
