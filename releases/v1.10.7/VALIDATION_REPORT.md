# SUNAH Project Estimator AI v1.10.7 — Validation Report

**Release status:** hardened test candidate for controlled engineering use; not a certified estimating platform.

## Scope and completed tests

Six completed regression suites passed **111 assertions**:

- 59 baseline checks.
- 22 adversarial DXF checks.
- 5 AutoCAD-style checks.
- 11 commercial eligibility checks.
- 8 commercial hardening checks.
- 6 hallucination-hardening checks.

The legacy `test_adversarial_v110.py` harness did not exit within the 90-second bounded run. It printed 25 passing cases before timeout; those cases are not counted in the 111 completed assertions.

## v1.10.7 hallucination safeguards

- Reject forged free-text confidence claims.
- Reject duct plan polygon area presented as developed sheet-metal area, including disguised layer/item identifiers.
- Reject dimensionally incompatible measurement units.
- Keep unapproved mapping rows explicitly unverified.
- Require approver, ISO date, and mapping revision declarations before a mapping is labelled as reviewed.

## Limitations

- Approval declarations are not cryptographic identity verification and do not authenticate source drawings.
- The parser measures only supported DXF entity geometry; it does not infer MEP semantics from arbitrary CAD linework.
- Developed duct sheet-metal area is not calculated by this parser. A separately validated perimeter × centerline-length method is required, with fittings, transitions, and waste handled separately.
- Test success does not certify general engineering correctness, code compliance, drawing completeness, or a universal model hallucination rate.
- The commercial provenance/trust limitations documented in v1.10.6 remain unless separately addressed.

## Package publication

This repository update contains release documentation. The complete ZIP package, including binary logo and sample XLSX workbooks, has not yet been attached as a GitHub Release asset.
