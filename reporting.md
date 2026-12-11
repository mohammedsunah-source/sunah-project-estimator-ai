# Engineering Reporting, References, and Assumptions

## Required report structure
1. **Project and scope:** project identifier, drawing/document revisions, disciplines, included and excluded scope.
2. **Source register:** filenames, revisions, dates, sheets, schedules, and source identifiers.
3. **Input provenance:** extracted, user-provided, manufacturer-provided, code default, assumed, calculated, and unknown values.
4. **Methodology:** equations, measurement rules, units, software/method version, and applicable standards.
5. **Results:** room → zone → floor → building or BOQ item hierarchy, with explicit units and appropriate precision.
6. **Reconciliation:** drawing/BOQ/schedule comparisons, variances, suspected duplicates, and unresolved conflicts.
7. **Assumptions and exclusions:** each assumption, reason, source, applicability, impact, and approval status.
8. **Warnings and limitations:** incomplete extraction, unsupported entities, missing inputs, uncertainty, and scope boundaries.
9. **Verification:** tests actually executed, independent checks, reviewer, and review status.

## Reference discipline
- Cite standard name, edition/year, section/table/equation, and publisher where verified.
- Distinguish a mandatory code requirement from a handbook recommendation, project specification, manufacturer instruction, or engineering assumption.
- Never invent page numbers, clauses, table IDs, code editions, or quotations.
- If the exact reference is not verified, say so and mark it for confirmation.
- Apply the governing jurisdiction and contract hierarchy; document conflicts rather than silently resolving them.

## Assumption register
For each assumption record:
- Unique ID and affected system/room/item
- Missing input and why it matters
- Adopted value and unit
- Classification: code default, standard recommendation, project convention, or engineering assumption
- Source and exact reference, when verified
- Applicability and rationale
- Sensitivity/impact where material
- Status: proposed, accepted by authorized reviewer, or rejected

Do not disguise an engineering assumption as measured data or a confirmed code requirement. Where no defensible default exists, request the missing input or report a bounded scenario rather than inventing a single definitive value.

## Status language
Use precise statuses: extracted, calculated, estimated, assumed, partially verified, verified, pending review, rejected, or not assessed. Do not use approved, compliant, certified, or construction-ready unless the responsible authority/person has formally established that status.
