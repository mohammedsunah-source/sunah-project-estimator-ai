# SUNAH Project Estimator AI v1.10.8

## Reconciliation hardening

- Replaced permissive comma stripping in reconcile.py with strict numeric parsing. Ambiguous decimal-comma values such as 1,5 and 1.234,5 are rejected; unambiguous US thousands notation such as 1,234.5 is accepted.
- Reconciliation now uses the shared canonical unit registry. Equivalent aliases such as m and lm can be compared as the same unit family; dimensionally different units remain blocked and no physical conversion is inferred.
- All reconciliation CSV output text is neutralized against spreadsheet formula injection, including evidence, descriptions, IDs and action text.
- Added four regression assertions for decimal ambiguity, thousands notation, unit aliases and formula injection.

## Validation

Local tests on the v1.10.8 working tree:
- Baseline suite passed.
- Adversarial suite: 26 passed, 0 failed.
- AutoCAD-style suite: 5 passed.
- Commercial gate: 11/11 passed.
- Commercial hardening: 8/8 passed.
- Hallucination hardening: 6/6 passed.
- Legacy hostile harness: all checks passed.
- 20,000-offer workbook build/read-back: passed in 10.93 seconds.

GitHub Actions now installs LibreOffice Calc and openpyxl, and runs the 20,000-offer stress check. CI completion is tracked separately; these tests do not certify general engineering correctness or authenticate source documents, approvals, supplier quotations, or drawing completeness.
