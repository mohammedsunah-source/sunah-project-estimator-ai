# Public DXF test fixture attribution

The file `public_open_office_hvac_cc0_subset.dxf` is a deliberately small extracted subset of the HVAC entities in:

- Title: HVAC layout plan, open-plan office 30 x 20 m, FCUs
- Publisher/source: Innerscene Drawing Library
- Source page: https://www.innerscene.com/tools/library/drawings/hvac-layout-plan-open-plan-office-30-x-20-m-fcus-72900efc
- Download endpoint used for inspection: https://www.innerscene.com/api/library/hvac-layout-plan-open-plan-office-30-x-20-m-fcus-72900efc/download
- Stated licence: CC0 1.0 Universal / public domain dedication
- File description: DXF in millimetres, HVAC layers, FCUs, supply/return ductwork, fresh-air duct, condensate drains, chilled-water flow/return, architectural context and schedules.

Only a small subset of source entities was extracted into the fixture. It preserves their original coordinates, entity types, layers and paper-space flag. The subset is not the complete drawing and must not be used for design or estimating. Its purpose is to verify that paper-space entities are detected and excluded from measured model-space quantities.

The source page describes the full file as 297 KB and says it is released under CC0. The test suite does not claim that the entire drawing was quantified. The complete source was inspected for entity composition; the bundled fixture is the local executable regression input.
