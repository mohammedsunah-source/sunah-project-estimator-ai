# SUNAH Project Estimator AI — v1.14.0

Restructures the skill instructions into one module per task, adds eight Claude Code subagents, and fixes two scripts that failed when run as `SKILL.md` instructs. Calculation behaviour of the scripts is unchanged.
This is still a screening and estimating aid; every result needs engineer review before pricing, award or submission.

## 1. One module per task (`SKILL.md`, `references/`)
- `SKILL.md` keeps the core rules (operating principles, scope, mode selection, approval and security gates, output structure) and a routing table; each workflow step names the module to read.
- Existing text from `SKILL.md`, `references/estimating-methodology.md` and `references/procurement-workflow.md` was moved word for word into: `boq-reconciliation.md`, `drawing-takeoff.md`, `bundled-scripts.md`, `ductwork.md`, `pricing-quotations.md`, `equipment-technical-review.md`, `cost-buildup.md`, `material-submittals.md` and `estimate-report.md`. A line-by-line check confirmed every original line is still present; only four old pointer sentences were replaced.
- New modules: `chilled-water.md`, `cooling-load.md`, `testing-commissioning.md`, `plumbing-drainage.md`, `fire-protection.md`, `electrical.md`. They state the scope boundary (the estimator measures, checks and prices designed systems; it does not size networks, select equipment or calculate cooling loads) and add no design values: criteria, test pressures and capacities come only from project documents, and missing data is a HOLD.
- `references/estimating-methodology.md` now holds the general measurement rules and the module index.

## 2. Claude Code subagents (`.claude/agents/`)
Used only when the repository is opened in Claude Code; the skill works without them on claude.ai.
- Estimating: `boq-validator`, `drawing-takeoff`, `quote-analyst`, `submittal-builder`.
- Research: `research-agent` (primary sources with publisher, URL, access date and confidence; no confidential project data in search queries; no reconstruction of licensed standard tables).
- Review (read-only): `engineering-reviewer` (units, methods, duct area → thickness → mass chain, hydraulics, capacity consistency, recalculation of samples), `estimate-reviewer` (sources, assumptions, double counting, cost completeness), `code-reviewer` (repository diffs against `CLAUDE.md`, `testing.md`, `security.md`; runs the suites).
- Every agent carries the core rules and returns a fixed short report. None sends emails or approves anything; supplier emails stay in the main conversation, where the engineer approves each one.

## 3. Fix: scripts under `python3 -I` (`duct_area.py`, `duct_mass.py`)
- Defect: `SKILL.md` says to run the bundled scripts with `python3 -I`, but isolated mode removes the script folder from `sys.path`, so these two scripts failed to import `dxf_takeoff` / `common`. `run_estimate.py` was not affected because it starts them without `-I`.
- Both scripts now add their own folder to `sys.path`, like the other scripts.

## Tests and CI
- New `tests/test_isolated_mode.py`: starts all eight scripts with `-I` (6/8 before the fix, 8/8 after); added to CI.
- New CI steps: every module file named in `SKILL.md` and `references/` must exist; subagent frontmatter (name = file name, description, tools) must parse and every `references/`, `templates/`, `scripts/` path they name must exist.
- All earlier suites pass unchanged.
