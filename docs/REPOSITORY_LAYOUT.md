# Repository layout

Editable source-of-truth structure:

- `SKILL.md` — skill instructions and version.
- `scripts/` — deterministic Python processing and validation scripts, including the legacy DXF takeoff and the multi-format drawing intake adapter.
- `references/` — engineering methodology and workflow references.
- `templates/` — editable CSV/Markdown templates.
- `tests/` — deterministic, adversarial, regression and adapter integration tests.
- `examples/` — sanitized fixtures and expected outputs.
- `assets/` — visual assets (binary files may be managed separately).
- `.github/workflows/tests.yml` — automated regression execution.

The historical v1.10.7 ZIP under `imports/` is an archived import artifact. The unpacked source folders are the files to edit and test. Feature work should be developed on isolated branches and reviewed through pull requests; do not merge into `main` without explicit approval.
