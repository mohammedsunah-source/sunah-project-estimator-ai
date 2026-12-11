# v1.10.4 tax and freight workflow acceptance tests

1. Project country known: assistant checks the current official government/revenue source for the standard tax rate and records URL, rate, effective date (if available), and check date; it does not ask the engineer to type a publicly verifiable rate.
2. Country unclear: assistant asks for the project country/destination before selecting a tax jurisdiction; it never uses the engineer's current location as a proxy.
3. Exempt/zero-rated/uncertain transaction: assistant does not blindly apply the standard rate; it asks for or flags the applicable tax treatment and shows pre-tax costs while unresolved.
4. Supplier quote includes freight: use the quoted freight and label it `Quoted` with source evidence.
5. Supplier quote omits freight and no reliable logistics price is available: ask once for a project-level fixed amount or percentage, including currency/base and per-order/per-line scope.
6. Reuse the engineer-confirmed freight allowance for other project lines, unless a supplier-specific freight value or explicit override exists.
7. An engineer-entered freight allowance is labelled `Estimated allowance`; it can feed an `Estimated delivered cost` scenario but never a `LOWEST supplier quote` flag.
8. Questions about country, tax treatment, freight allowance and unknown units are consolidated into one clarification message.
9. No missing tax or freight is silently converted to zero.
10. Official tax research and engineer-entered allowances retain provenance and are distinguishable in the assumptions register and workbook.
