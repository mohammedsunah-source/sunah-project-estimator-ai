# SUNAH Project Estimator AI v1.10.7 — Test Report

## Completed regression suites

| Suite | Assertions | Result |
|---|---:|---|
| `tests/run_tests.py` | 59 | PASS |
| `tests/test_adversarial.py` | 22 | PASS |
| `tests/test_autocad_style.py` | 5 | PASS |
| `tests/test_qa_v1102.py` | 11 | PASS |
| `tests/test_v1110_hardening.py` | 8 | PASS |
| `tests/test_hallucination_hardening_v1107.py` | 6 | PASS |
| **Completed total** | **111** | **111 passed, 0 failed** |

The legacy `tests/test_adversarial_v110.py` printed 25 passing cases in the latest bounded run but did not complete before the 90-second timeout. It is **not counted** in the 111 completed assertions.

## New protections verified

1. Free-text confidence claims such as `100% verified` are rejected.
2. Duct plan polygons cannot be passed off as developed sheet-metal area, including disguised layer/item identifiers and unfolded-sheet notes.
3. Dimensional unit mismatches (for example, `length` with `m2`) are rejected.
4. Unapproved mapping rows are labelled `Unverified mapping — review`.
5. Approval declarations require approver, ISO date, and revision, and are not represented as authenticated verification.

## Boundaries

- Mapping approval fields are declarations and do not cryptographically authenticate a person or source drawing.
- The DXF parser measures only supported entity geometry and does not infer MEP semantics from arbitrary CAD linework.
- Developed duct sheet-metal area is not computed by this parser. Use a separately validated perimeter × centerline-length method and account for fittings/transitions/waste separately.
- Passing these suites is not a certification of engineering correctness, code compliance, drawing completeness, or model hallucination rate in every prompt.
- Commercial provenance/trust limitations documented for v1.10.6 remain unless independently addressed by their own controls.
