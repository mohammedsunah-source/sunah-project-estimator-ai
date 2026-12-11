# Contributing to SUNAH Project Estimator AI

## Source of truth
The editable source of truth is this repository. Do not use a generated ZIP as the only maintained copy.

## Change workflow
1. Create a branch named `work/<topic>` or `fix/<topic>`.
2. Make the smallest safe change and update the relevant regression tests.
3. Run the same test commands used in `.github/workflows/tests.yml`.
4. Open a pull request to `main`; include the defect, reproduction case, change, and test evidence.
5. Do not merge a failing engineering or commercial-control regression.

## Engineering safeguards
- Never weaken a fail-closed validation gate merely to make a test pass.
- Preserve source provenance and distinguish measured, document-derived, assumed, and unverified values.
- Do not rank estimated freight as a supplier quotation.
- Never claim a test suite certifies general engineering correctness or code compliance.
- Any change to quantity formulas, unit dimensions, pricing eligibility, or tax/freight evidence requires a regression test.

## Release process
Update the version in `SKILL.md`, changelog, and test report together. Tag releases as `vX.Y.Z` only after CI passes.
