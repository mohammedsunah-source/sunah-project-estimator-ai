# Source Tree Manifest

**Verified branch:** `main`  
**Verified source commit before this documentation correction:** `6dc175d21aa479145eec854b1d30ad520b4e3169`  
**Active version:** `1.14.0` (from the `version` field in root `SKILL.md`).

## Finding

The source tree is **present and unpacked** in the repository root. It is not waiting for the v1.10.7 ZIP to be extracted. The recursive Git tree at the verified commit contained 98 entries, including the following active source directories and files:

| Path | Purpose | Verified contents |
|---|---|---|
| `SKILL.md` | Main skill instructions | Present |
| `scripts/` | Executable Python engines | 8 Python modules |
| `tests/` | Regression and adversarial suites | Test runners, stress tests, and drawing/duct tests present |
| `references/` | Skill modules, one file per task (index in `estimating-methodology.md`) | Present |
| `.claude/agents/` | Claude Code subagents (optional) | Present |
| `templates/` | Input and reporting templates | Includes duct material and SMACNA lookup templates |
| `examples/` | Sanitized fixtures and sample projects | Present |
| `docs/` | Repository and format documentation | Present |
| `.github/workflows/tests.yml` | CI regression workflow | Present |

Key active files include:

- `scripts/dxf_takeoff.py`
- `scripts/drawing_reader.py`
- `scripts/reconcile.py`
- `scripts/duct_area.py`
- `scripts/duct_mass.py`
- `tests/run_tests.py`
- `tests/test_drawing_reader.py`
- `tests/test_duct_area.py`
- `tests/test_duct_mass.py`
- `tests/test_isolated_mode.py`

## Version distinction

- `imports/SUNAH-Project-Estimator-AI-v1.10.7-GitHub-Ready.zip` is a historical v1.10.7 archive.
- `releases/v1.10.7/` contains historical release notes and test/validation reports.
- Root `SKILL.md` is the active source and declares v1.14.0.
- Root `README.md` and this manifest point to the unpacked source tree. Do not describe the old ZIP as the missing active source, and do not import it over the newer tree.

## CI verification

At the verified source commit, GitHub Actions run [49207466571](https://github.com/mohammedsunah-source/sunah-project-estimator-ai/actions/runs/49207466571) completed successfully. Both jobs passed:

- `regression`
- `legacy-hostile-harness`

This confirms the checked-in source tree satisfied the workflow's required-source-tree check and test steps at that commit. It does not certify every possible engineering input or project condition.

## Import safety

The import workflow must reject an archive whose declared skill version is less than or equal to the current root `SKILL.md` version. It must merge files non-destructively rather than deleting existing source directories. This prevents a historical v1.10.7 package from downgrading or erasing current work.
