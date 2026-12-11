# SUNAH Project Estimator AI

**Current engineering skill release: v1.10.7**

A traceable MEP estimating and procurement skill for BOQ validation, DXF quantity takeoff, drawing-to-BOQ reconciliation, supplier quotation review, commercial comparison, material submittals, and estimate reporting.

## v1.10.7 — Hallucination hardening

- Rejects free-text confidence claims such as `100% verified`.
- Rejects duct plan-polygon area when it is presented as developed sheet-metal area, including disguised item/layer identifiers.
- Validates measurement units against measurement dimensions.
- Labels mapping rows as unverified until required approval declarations are supplied.
- Keeps human approval declarations distinct from cryptographic identity/source authentication.

## Validation

The six completed regression suites passed **111 assertions** (59 baseline, 22 adversarial DXF, 5 AutoCAD-style, 11 commercial-gate, 8 commercial hardening, and 6 hallucination hardening). The legacy 30-case hostile harness did not exit within the bounded run and is not counted as passed. Passing tests do not certify general engineering correctness or code compliance.

See:
- [v1.10.7 release notes](releases/v1.10.7/CHANGELOG.md)
- [v1.10.7 test report](releases/v1.10.7/TEST_REPORT.md)
- [v1.10.7 validation report](releases/v1.10.7/VALIDATION_REPORT.md)

**Package note:** this repository update contains release documentation. The complete ZIP package (including binary logo and sample XLSX workbooks) still needs to be attached as a GitHub Release asset.
