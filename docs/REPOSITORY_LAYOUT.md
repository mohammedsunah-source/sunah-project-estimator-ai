# Repository layout

The active editable source-of-truth is the unpacked root-level source tree for the current skill release, v1.14.0 (the version field in `SKILL.md` is authoritative).

- `SKILL.md` — current skill instructions and release metadata.
- `scripts/` — deterministic Python processing and validation scripts, including legacy DXF takeoff, multi-format drawing intake, BOQ reconciliation, developed duct-area calculation, and evidence-gated duct sheet-mass calculation.
- `references/` — skill modules, one file per task: `estimating-methodology.md` (general rules and module index), `boq-reconciliation.md`, `drawing-takeoff.md`, `ductwork.md`, `chilled-water.md`, `cooling-load.md`, `plumbing-drainage.md`, `fire-protection.md`, `electrical.md`, `testing-commissioning.md`, `pricing-quotations.md`, `equipment-technical-review.md`, `cost-buildup.md`, `material-submittals.md`, `procurement-workflow.md`, `email-monitoring-workflow.md`, `estimate-report.md`, `bundled-scripts.md`.
- `.claude/agents/` — Claude Code subagents (`boq-validator`, `drawing-takeoff`, `quote-analyst`, `submittal-builder`, `estimate-reviewer`, `research-agent`, `engineering-reviewer`, `code-reviewer`); optional, used only in Claude Code.
- `templates/` — editable CSV/Markdown templates.
- `tests/` — deterministic, adversarial, regression, stress, and adapter integration tests.
- `examples/` — sanitized fixtures and expected outputs.
- `assets/` — visual assets (binary files may be managed separately).
- `.github/workflows/tests.yml` — automated regression execution.

The ZIP under `imports/` is the historical v1.10.7 package archive. It is not the active source tree. It must not be re-imported over the newer v1.14.0 source. See [SOURCE_TREE_MANIFEST.md](SOURCE_TREE_MANIFEST.md).

Feature work should be developed on isolated branches and reviewed through pull requests. Direct changes to `main` require explicit user authorization.
