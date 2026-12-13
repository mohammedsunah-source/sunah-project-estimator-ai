# SUNAH Cooling Load integration

## Architecture

SUNAH Project Estimator AI remains the primary MEP workflow. SUNAH Cooling Load AI remains an independent specialist repository and is connected as a **Git submodule**, pinned to an exact upstream commit. Neither repository's `main` branch is modified by this integration branch.

- Upstream: https://github.com/mohammedsunah-source/sunah-cooling-load-skill
- Pinned commit: `676d3676743145a71f66fb8c242464996348197b`
- Submodule path: `vendor/sunah-cooling-load-skill`
- License: MIT; the upstream repository's original LICENSE is retained.

Clone or initialize the estimator repository with submodules:

```bash
git clone --recurse-submodules https://github.com/mohammedsunah-source/sunah-project-estimator-ai.git
# or, in an existing clone:
git submodule update --init --recursive
```

Updating the engine requires an explicit reviewed submodule pointer update and rerunning both repositories' regression tests.

## Runtime entry point

```bash
python scripts/cooling_load_adapter.py path/to/complete_rts_input.json \
  --project-id PROJECT-001 --project-name "Example Office"
```

The adapter creates a unique output directory under `outputs/cooling_load/<project_id>/`, captures the input and SHA-256, runs the engine self-test, executes RTS with sensitivity analysis, runs the blocking audit, and writes an `integration.json` manifest containing project identity, pinned engine commit, calculation status, room results, building totals, audit findings and output paths.

A failed self-test, calculation, or audit blocks release. No BOQ source data are overwritten. The adapter does not send RFQs, place orders or make financial commitments.

## Input contract and limitations

The adapter accepts a **complete RTS input JSON** documented in `vendor/sunah-cooling-load-skill/references/calculation-method.md`. It does not fabricate thermal constructions, occupancy, internal gains, glazing, infiltration, ventilation, weather design conditions or hourly schedules.

This phase does **not** automatically translate a generic estimator DXF/BOQ into a complete RTS input. The cooling engine's DXF extractor is available inside the submodule, but geometric extraction alone cannot establish U-values, SHGC, construction layers, occupancy, internal equipment gains or design weather. Automatic DXF-to-RTS input mapping is a separate phase and must preserve measured/document-derived/assumed/unverified provenance.

A successful adapter status of `calculated` means execution and audit completed without blocking errors; it is not engineering approval. Preserve the engine's `calculation_status` (`preliminary`, `weather_based`, or `final`) and require qualified engineer review. Historical ERA5 reanalysis is not percentile design weather.

## CI coverage

Estimator CI initializes the submodule and runs the cooling engine's conservation, internal-gain, standards-resolver, weather, design-basis and adversarial tests, followed by estimator integration tests for project isolation, malformed input and path traversal. Passing software tests is not independent certification of engineering calculations.
