# Repository layout

Expected editable project structure:

- `SKILL.md` — skill instructions and version.
- `scripts/` — deterministic Python processing and validation scripts.
- `references/` — engineering methodology and workflow references.
- `templates/` — editable CSV/Markdown templates.
- `tests/` — deterministic, adversarial, and regression tests.
- `examples/` — sanitized fixtures and expected outputs.
- `assets/` — visual assets (binary files may be managed separately).
- `.github/workflows/tests.yml` — automated regression execution.

The repository initially received release documentation only. The full source tree from the v1.10.7 ZIP must be imported before CI can run successfully.
