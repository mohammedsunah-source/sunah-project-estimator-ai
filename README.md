# SUNAH Project Estimator AI

**Current documented release:** v1.10.7

A traceable MEP estimating and procurement skill for BOQ validation, DXF quantity takeoff, drawing-to-BOQ reconciliation, supplier quotation review, commercial comparison, material submittals, and estimate reporting.

## Repository status

This repository is being established as the editable source of truth. The current commit contains release documentation, repository contribution rules, and a GitHub Actions regression workflow scaffold. **The full v1.10.7 source tree has not yet been imported**, so the CI workflow intentionally skips test execution until `SKILL.md`, `scripts/`, and `tests/` are present.

The GitHub connector has read/write access to this repository. It can inspect and edit text source files, create branches and commits, review changes, and read workflow results. The connector does not currently provide a direct upload action for the locally attached binary ZIP; the initial source import must therefore be completed once through GitHub's web interface or a Git client.

## Expected source layout

See [repository layout](docs/REPOSITORY_LAYOUT.md) and [contribution workflow](CONTRIBUTING.md).

## v1.10.7 release notes

- Rejects free-text confidence claims such as `100% verified`.
- Rejects duct plan-polygon area when presented as developed sheet-metal area, including disguised item/layer identifiers.
- Validates measurement units against measurement dimensions.
- Labels mapping rows as unverified until required approval declarations are supplied.
- Keeps human approval declarations distinct from cryptographic identity/source authentication.

## Validation record

See:
- [v1.10.7 release notes](releases/v1.10.7/CHANGELOG.md)
- [v1.10.7 test report](releases/v1.10.7/TEST_REPORT.md)
- [v1.10.7 validation report](releases/v1.10.7/VALIDATION_REPORT.md)

The published test report counts 111 completed assertions. The legacy hostile harness did not exit within its bounded run and is not counted as passed. Passing those suites does not certify general engineering correctness or code compliance.
