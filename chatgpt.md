# SUNAH Project Estimator AI — ChatGPT Engineering Context

Last updated: 2026-12-11
Current release: v1.14.0 (the v1.10.8 findings below are kept as history)
Primary branch: main
Latest verified CI commit: 891eb4b1562031f07058c258430a4102ff421719
Latest verified GitHub Actions run: https://github.com/mohammedsunah-source/sunah-project-estimator-ai/actions/runs/48722648017

## Purpose of this file

This file is the handover and continuity note for ChatGPT and other assistants working on this repository. Read it before proposing or making code changes. Treat the repository as the source of truth; verify the current branch, files, release version, and CI status rather than assuming this note is still current.

## Current repository state

The full skill source package has been imported into the repository. The repository includes the skill definition, Python scripts, regression/adversarial tests, references, templates, examples, and assets.

Key files:
- `SKILL.md`: skill behavior, engineering constraints, supported scope, and operating workflow.
- `scripts/dxf_takeoff.py`: DXF inspection and drawing takeoff.
- `scripts/reconcile.py`: BOQ-to-takeoff reconciliation.
- `scripts/unit_registry.py`: shared canonical unit registry.
- `scripts/boq_validate.py`: BOQ validation.
- `scripts/build_workbook.py`: estimate / quotation workbook generation.
- `tests/`: regression, adversarial, hallucination-hardening, commercial-gate, and stress tests.
- `.github/workflows/tests.yml`: GitHub Actions test workflow.

## Confirmed defects, attacks, and fixes

### 1. Ambiguous decimal-comma quantity parsing

**Defect:** The earlier reconciliation parser removed commas indiscriminately. A value such as `1,5` could be interpreted as `15`, creating a false quantity match.

**Fix in v1.10.8:** `scripts/reconcile.py` now uses strict parsing. Ambiguous decimal-comma forms such as `1,5` and `1.234,5` are rejected rather than guessed. Unambiguous US thousands notation such as `1,234.5` is accepted. Non-finite numeric values are rejected.

**Regression evidence:** `tests/test_adversarial.py` checks rejection of `1,5`, acceptance of `1,234.5`, and the resulting reconciliation statuses.

### 2. Equivalent unit aliases mismatched

**Defect:** The reconciliation logic compared unit strings literally, so aliases such as `m` and `lm` could be reported as different despite representing the same linear-metre unit family in the shared registry.

**Fix in v1.10.8:** Reconciliation calls `canonical_unit()` from `scripts/unit_registry.py`. Equivalent registered aliases are normalized before comparison. This does **not** authorize conversion between different dimensions (for example, length to area or mass).

**Regression evidence:** `tests/test_adversarial.py` checks that a BOQ item in `lm` matches a takeoff item in `m`. Existing commercial tests also check that dimensionally distinct units such as `mm` and `m` are not silently ranked together.

### 3. CSV formula injection in reconciliation exports

**Defect:** Untrusted text fields, including evidence strings, could begin with spreadsheet formula characters and become active formulas when a CSV is opened in spreadsheet software.

**Fix in v1.10.8:** `scripts/reconcile.py` applies a neutralization function to exported text fields. Formula-like text beginning with `=`, `@`, or nonnumeric `+` / `-` is prefixed with an apostrophe. Plain numeric values, including numeric variance percentages, remain numeric text so existing variance reporting is preserved.

**Regression evidence:** `tests/test_adversarial.py` supplies a malicious `=HYPERLINK(...)` evidence value and verifies that it is neutralized in the generated CSV. The broader adversarial suite also checks formula neutralization in workbook and findings outputs.

### 4. Forged confidence / verification wording in DXF mappings

**Attack:** A mapping file can contain free-text claims such as `100% verified` or `AI fully verified` to make an unverified quantity appear authoritative.

**Hardening present in v1.10.7 and retained in v1.10.8:** Confidence is restricted to the accepted controlled values `low`, `medium`, or `high`. Unapproved mappings remain labelled `Unverified mapping — review`. A declaration of approval requires an approver, ISO date, and revision, and is labelled as a declaration rather than an authenticated verification.

**Regression evidence:** `tests/test_hallucination_hardening_v1107.py` checks forged confidence rejection, unapproved mapping status, and explicit non-authenticated approval declaration wording.

**Residual limitation:** The software validates the presence and format of approval declarations; it does not authenticate the person's identity, signature, authority, or the provenance of the source file.

### 5. Duct plan area misrepresented as developed sheet-metal area

**Attack:** A duct polygon's plan-view area could be mapped or described as developed sheet-metal surface area, including through disguised layer/item identifiers.

**Hardening present in v1.10.7 and retained in v1.10.8:** Duct-related plan polygon area is blocked from being presented as developed sheet area. The checks consider duct-related identifiers and descriptions, not only one exact layer name.

**Regression evidence:** `tests/test_hallucination_hardening_v1107.py` checks both direct and disguised duct-area mapping attempts.

### 6. Dimensionally incompatible takeoff units

**Attack:** A length measurement could be assigned an area unit (for example, `length` with `m2`) and produce a nonsensical quantity.

**Hardening present in v1.10.7 and retained in v1.10.8:** Measurement units are checked against the measurement dimension; incompatible assignments are rejected.

**Regression evidence:** `tests/test_hallucination_hardening_v1107.py` includes a length-with-area-unit rejection test.

### 7. Tax and freight evidence / supplier ranking controls

**Earlier risk:** Numeric tax or freight values alone are not adequate evidence. Estimated freight must not be represented as a supplier quote, and incomplete tax/freight evidence must not silently qualify a quotation for ranking.

**Hardening described by the current SKILL.md (v1.10.8, retaining v1.10.7 controls):**
- Supplier-quoted freight eligibility requires a supplier-quoted basis plus source, date, publisher, and route/scope evidence.
- Web/carrier freight benchmarks and engineer allowances remain separate estimates and are not ranked as supplier-quoted freight.
- Tax ranking requires tax basis, source, date, publisher, and applicability.
- The workbook includes an `Assumptions & Evidence` sheet.
- A shared unit registry is used across BOQ validation and quotation comparison.

**Regression evidence:** `tests/test_v1110_hardening.py` checks incomplete tax evidence is held, supplier freight evidence requirements, estimated web freight exclusion from supplier ranking, and dimensionally different units blocking ranking.

**Residual limitation:** A complete-looking evidence record is not proof that the source is genuine, current, applicable to the project, or legally authoritative. A human must verify it.

## Verified test results

Latest verified run: GitHub Actions run `48722648017`, commit `891eb4b1562031f07058c258430a4102ff421719`.

Observed successful results in the run logs:
- Baseline regression suite: `ALL PASSED`.
- Adversarial suite: `SUMMARY 26 passed; 0 failed`.
- AutoCAD-style suite: passed (5 checks).
- Commercial gate: `11/11 PASS; 0 FAIL`.
- Commercial hardening: `8/8 PASS; 0 FAIL`.
- Hallucination hardening: six checks are included in the workflow and completed successfully.
- Legacy hostile harness: completed successfully; its logs include hostile CSV/BOQ inputs, malformed data, injection payloads, large files, and 20,000-offer processing.
- 20,000-offer workbook build and read-only verification: passed in 9.48 seconds; output size 5,084,867 bytes.
- Regression job also completed package metadata and Python compile verification successfully.

Do not quote the earlier 10.93-second local stress result as the latest CI timing; the latest verified CI log reports 9.48 seconds.

## Known limitations and unresolved validation work

1. Passing these finite tests does not prove the system is hallucination-free or correct for every project.
2. A syntactically valid mapping or evidence declaration is not authenticated proof of approval or source authenticity.
3. DXF support is bounded. Unsupported geometry must remain partial/unmeasured and be reviewed; never silently approximate unsupported entities.
4. Drawing completeness, layer semantics, scale/units, xrefs, blocks, model space versus paper space, coordinate systems, and project-specific drafting conventions can affect takeoff quality.
5. Engineering code compliance must be tied to the project's adopted code edition and specific clauses; do not fabricate clause references.
6. Pricing and market data must carry source, date, currency, location, scope, and inclusions/exclusions. A benchmark is not a supplier quotation.
7. A real-project acceptance test is still required: compare the tool's takeoff and estimate against a complete MEP project with consultant-reviewed drawings, BOQ, specifications, and independently checked reference quantities.
8. Human engineering review remains mandatory before commercial commitment, procurement, submission, or construction use.

## Rules for future ChatGPT work

- Start by checking the latest commit, release version, and Actions status. This document can become stale.
- Inspect the actual code and relevant tests before changing behavior.
- Make minimal, reviewable changes; do not rewrite unrelated modules.
- Add a regression test for every confirmed defect before or with its fix.
- Preserve fail-closed behavior: missing, ambiguous, unsupported, or conflicting evidence must be marked for review, not guessed.
- Never silently convert units across physical dimensions.
- Never claim a quantity is measured, verified, approved, compliant, or supplier-quoted unless the underlying evidence supports that exact claim.
- Keep assumptions, measured quantities, document-derived values, inferred values, and unverified mappings distinct.
- Run the full GitHub Actions workflow after changes. Report the exact commit, run URL, pass/fail results, and any skipped or non-blocking tests.
- Do not claim success based only on a local run, a workflow file existing, or a queued workflow.
- Update this file whenever a new defect is confirmed, fixed, or remains unresolved. Record the test name and evidence.
- Do not claim background monitoring or independent future execution. Work on the repository when the user asks and the GitHub integration is available.

## Release note

The current repository release is v1.14.0; see `releases/v1.14.0/CHANGELOG.md`. CI status is shown on the repository's Actions page. This is a software test status, not an engineering certification or warranty of quantity, estimate, procurement, or code-compliance accuracy.
