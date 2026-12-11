# v1.9.0 — Mode-selection manual QA

These are instruction-level acceptance cases, not automated parser tests.

1. New project, no mode stated: ask the user to choose BOQ Only or BOQ + Drawings before beginning project analysis.
2. User explicitly requests BOQ only: do not ask for or inspect DXF; complete BOQ-based tasks and mark drawing verification `Not included — BOQ Only`.
3. User explicitly requests BOQ + Drawings and supplies a supported DXF: perform BOQ review and drawing review as separate evidence streams; reconcile only compatible measured quantities.
4. BOQ + Drawings with no DXF: continue BOQ work; mark drawing analysis `Not completed — drawing file not supplied`.
5. BOQ + Drawings with corrupt/unsupported DXF: continue BOQ work; record the filename and failure; do not invent takeoff quantities.
6. BOQ + Drawings with partially readable DXF: report measured and unmeasured systems/items separately; do not imply complete reconciliation.
7. Drawings supplied but no BOQ: offer a separately labelled preliminary drawing scope review; do not claim BOQ reconciliation.
8. User already specified the mode in the initial request: do not ask the mode question again.

Pass condition: a DXF problem never blocks BOQ analysis, and the report always distinguishes BOQ status, drawing status and reconciliation status.
