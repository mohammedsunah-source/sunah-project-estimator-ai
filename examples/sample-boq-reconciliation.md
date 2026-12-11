# Sample MEP BOQ reconciliation, unit conversion and quotation evaluation

> Training example only. All project data, quantities, suppliers, rates, exchange rates and product details are fictional. They are not market quotations, approved technical data or measurement standards. Conversion assumptions are shown for demonstration and must be replaced with project-approved values.

## 1. Project basis

- Project: Sample Commercial Building
- Location: Riyadh, Saudi Arabia
- Currency: SAR
- Pricing date: Illustrative only
- Measurement basis: Sample contract preamble; net measured quantities, allowances shown separately
- Documents: Sample IFC takeoff register, BOQ, duct schedule and fictional supplier offers

## 2. Drawing takeoff and BOQ comparison

| Item | MEP scope | Drawing takeoff | BOQ qty | Original BOQ unit | Variance / status | Evidence |
|---|---|---:|---:|---|---|---|
| CHW-001 | DN100 chilled-water steel pipe | 102 m | 100 | m | +2.00%; review against project tolerance | M-IFC-101, mapped CHW layer |
| DCT-014 | 600×400 mm GI supply duct | 86 m² | 90 | m² | -4.44%; review against project tolerance | M-IFC-202, perimeter × segment length and fitting development |
| PLB-022 | DN50 drainage pipe | 48 m | 45 | m | +6.67%; review required | P-IFC-301, mapped drainage layer |
| DCT-021 | GI ductwork, 500×300 mm | 42 m² | — | — | Potential missing BOQ item; not priced or treated as approved variation | M-IFC-203, schedule row D-21 |

Variance formula: `(drawing quantity − BOQ quantity) ÷ BOQ quantity × 100`. A missing BOQ item has no meaningful percentage variance; record it as a scope exception and verify contract responsibility.

## 3. Unit mismatch: duct area to theoretical sheet mass

Assume, solely for this worked example, a hypothetical variant of item DCT-014 whose BOQ unit is kg (in Section 2 above it is m²), while the drawing takeoff is 86.0 m² of developed sheet area. The project specification is assumed to state 0.8 mm sheet thickness and the illustrative density below.

`Mass = developed area × thickness × density`

`= 86.0 m² × 0.0008 m × 7,850 kg/m³ = 540.08 kg`

| Quantity basis | Value | Classification / note |
|---|---:|---|
| Net developed area | 86.00 m² | Document-derived |
| Assumed thickness | 0.0008 m | Assumed for example; verify gauge/thickness schedule |
| Assumed density | 7,850 kg/m³ | Illustrative steel density; verify material basis |
| Theoretical net sheet mass | 540.08 kg | Calculated; excludes reinforcement/flanges unless included in developed area |
| Cutting/nesting waste | Not applied | Pending nesting plan or approved allowance |
| Gross procurement mass | 540.08 kg | Provisional only; not equivalent to installed BOQ mass without measurement-rule agreement |

Do not use this conversion as a universal SMACNA conversion factor. Confirm material, coating, actual thickness, density, seams, reinforcement, flanges, stiffeners and the BOQ measurement rule. Do not convert a linear metre of duct to kg without duct dimensions and fitting/development information.

## 4. Assumptions batch — draft estimate without repeated stop points

| Parameter | Draft value | Classification | Basis | Engineer action |
|---|---|---|---|---|
| CHW pipe wastage | 3% | Assumed | Fictional scenario pending stock-length/cut plan | Confirm or replace |
| Duct sheet wastage | Not applied | Pending input | No nesting plan supplied | Provide sheet layout or approve scenario |
| Labour productivity | Pending input | Unverified | No project history or approved productivity schedule | Provide crew norms or authorize benchmark source |
| Supports spacing | As per approved detail only | Pending input | No support detail in sample package | Provide support detail |

CHW-001 gross procurement length in this illustration: `102.0 × (1 + 0.03) = 105.06 m`. The 3% is a fictional assumption, not a recommended industry default. Net measured quantity remains 102.0 m.

## 5. Foreign-currency quotation and landed-cost normalization

Fictional offer for a specified valve package: Supplier A quotes EUR 1,000 excluding VAT and freight. For arithmetic demonstration only, assume a sourced/approved conversion rate of 1 EUR = 4.10 SAR. Supplier B quotes SAR 4,500 including VAT, delivered. Assume VAT is 15% solely for this fictional calculation; actual tax treatment must be verified for the transaction. Supplier A freight is assumed SAR 200 and VAT is assumed applicable to the stated taxable base.

| Component | Supplier A | Supplier B |
|---|---:|---:|
| Quoted amount | EUR 1,000 | SAR 4,500 |
| Converted base | SAR 4,100 | SAR 3,913.04 excl. VAT (if 15% VAT included) |
| Freight | SAR 200 | Included (assumed from offer wording) |
| Tax | SAR 645 (15% × 4,300 assumed taxable base) | SAR 586.96 (included in gross) |
| Normalized delivered total incl. assumed VAT | SAR 4,945 | SAR 4,500 |
| Technical status | Clarification required | Clarification required |

This arithmetic does not establish which offer is better: technical compliance, actual VAT treatment, customs/duties, delivery location, Incoterm, freight scope, quantity, warranty and validity must first be confirmed. Preserve the original EUR quote alongside the converted SAR comparison and record the exchange-rate source/date. If VAT is not recoverable or tax treatment differs, present the applicable cost basis separately.

## 6. TBE/CBE sample

| Criterion | Project requirement | Supplier A | Supplier B |
|---|---|---|---|
| Pressure rating | As specified | Not stated | Comply — fictional datasheet |
| Material/body | As specified | Deviation — alternative material | Comply |
| End connection | Flanged, specified standard | Comply | Comply |
| Warranty | Contract minimum | Not stated | 2 years — pending confirmation |
| Overall technical status | — | Clarification required / deviation | Technically compliant subject to document verification |

CBE ranking should be performed only after TBE closure and commercial normalization. A lower price does not make a technically non-compliant offer acceptable. If an alternative is proposed as value engineering, show it separately and obtain formal technical approval.

## 7. Cost completeness check

| Cost item | Included in sample? | Check before estimate release |
|---|---|---|
| Materials and installation | Partial | Complete rates and quantities |
| Supports/accessories/insulation | No | Confirm scope and avoid double counting |
| Pressure testing/flushing/TAB/commissioning | No | Confirm contract responsibility |
| Shop drawings and as-builts | No | Check deliverables matrix |
| 2-year operational spare parts | No | Include only if specified |
| Civil Defense/municipality approvals | No | Confirm applicability and responsible party |
| Freight, customs, offloading and storage | Partial | Normalize supplier delivery basis |
| Overheads, contingency, profit and VAT | No | Show separately with approved basis |

## 8. Exception and clarification register

| Ref | Issue | Required action |
|---|---|---|
| RFI-M-001 | CHW wastage shown as fictional 3% assumption | Confirm stock lengths and cutting plan |
| RFI-M-002 | Duct BOQ unit kg vs takeoff m² | Confirm measurement rule, material thickness and density |
| RFI-M-003 | DCT-021 appears on drawing/schedule but not BOQ | Confirm scope and contractual responsibility |
| RFI-C-001 | Supplier A quote in EUR; tax/freight basis assumed | Verify exchange rate, Incoterm, tax and delivery |
| RFI-T-001 | Supplier A has material deviation; Supplier B documents incomplete | Close TBE before commercial ranking |

## 9. Review outcome

- Original BOQ quantities and units remain unchanged.
- Unit conversions are separately calculated, sourced/assumed and auditable.
- A drawing item absent from the BOQ is recorded as a potential scope gap, not silently added to the BOQ.
- Foreign-currency offers are normalized only with an explicit exchange-rate source/date and transparent tax/freight assumptions.
- Technical compliance is evaluated before commercial ranking.
- This example is a training illustration, not a tender-ready estimate or contractual variation assessment.
