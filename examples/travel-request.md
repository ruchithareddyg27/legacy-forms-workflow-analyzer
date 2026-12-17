# Conversion report: TravelRequest

*InfoPath form* - source `travel-request.xsn`

| Effort points | Complexity | Suggested wave | Convert | Remediate | Redesign | Escalate |
|---:|---|---:|---:|---:|---:|---:|
| 53 | Complex | 3 | 20 | 4 | 1 | 2 |

## Decisions needed before build

- **Data connection: SOAP web service** (GetPerDiemRates): Decide who owns the service, how it authenticates, and whether premium licensing is approved.
- **Code-behind (FormCode.dll)**: Read the code: business logic must be re-homed and reviewed. Never migrate it blind.

## Data

9 fields (2 required, 2 in repeating groups).

| Field | Type | Required | Repeating group |
|---|---|---|---|
| traveler | requiredString | yes |  |
| destination | requiredString | yes |  |
| departDate | date |  |  |
| returnDate | date |  |  |
| costCenter | string |  |  |
| category | string |  | expense |
| amount | double |  | expense |
| needsVpApproval | boolean |  |  |
| financeNotes | string |  |  |

**Views:** Traveler, Finance review

**Data connections:**

- GetPerDiemRates (webServiceAdapter)
- CostCenters (xmlFileAdapter)
- SharePoint Library Submit (davAdapter, submit)

## Conversion plan

Sorted by disposition: items that need a decision or redesign come first.

| Disposition | Category | Legacy feature | Where | Modern target | Power Fx / detail |
|---|---|---|---|---|---|
| escalate | data connection | Data connection: SOAP web service | GetPerDiemRates | Custom connector or Power Automate HTTP flow | wsdlUrl=https://finance.contoso.local/rates.asmx?WSDL; serviceUrl=https://finance.contoso.local/rates.asmx; name=GetPerDiemRates |
| escalate | form feature | Code-behind (FormCode.dll) |  | Power Fx, Power Automate, or a plug-in | travelrequest.dll |
| redesign | data connection | Submit to a SharePoint form library (XML) | SharePoint Library Submit | SharePoint list with columns + SubmitForm | folderURL=https://contoso.sharepoint.com/sites/finance/TravelRequests; fileName=concat(my:destination, "-", now()) |
| remediate | control | Calculated value | Traveler / CTRL9 | Label with a Power Fx formula | `Text: Sum(expenses, amount)` |
| remediate | control | Repeating table | Traveler / expense | Gallery over a child SharePoint list or a collection |  |
| remediate | data connection | Data connection: XML file | CostCenters | SharePoint list or Excel table |  |
| remediate | rule | Action rule: set a field's value - expression needs manual rewrite | ruleSet_total / Normalize city | Power Fx (manual) | my:destination = translate(my:destination, 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')  (unsupported XPath: my:destination, translate() |
| convert | control | Section | Finance review / financeNotes | Container |  |
| convert | control | Rich text box | Finance review / financeNotes | Rich text editor |  |
| convert | control | Button | Traveler / GoToFinance | Button | Send to finance |
| convert | control | Button | Traveler / LookupRates | Button | Get per diem |
| convert | control | Text box | Traveler / amount | Text input |  |
| convert | control | Text box | Traveler / category | Text input |  |
| convert | control | Drop-down list (static values) | Traveler / costCenter | Dropdown / Combo box on a Choice column |  |
| convert | control | Date picker | Traveler / departDate | Date picker |  |
| convert | control | Text box | Traveler / destination | Text input |  |
| convert | control | Date picker | Traveler / returnDate | Date picker |  |
| convert | control | Text box | Traveler / traveler | Text input |  |
| convert | form feature | Multiple views |  | Multiple screens | Traveler, Finance review |
| convert | rule | Formatting rule: disable control | Finance review / financeNotes | DisplayMode property | `DisplayMode: If(needsVpApproval = "true" && costCenter = "CC100", DisplayMode.Disabled, DisplayMode.Edit)` |
| convert | rule | Action rule: switch view | GoToFinance / Send to finance | Navigate() to a screen | Finance review |
| convert | rule | Action rule: query a data connection | LookupRates / Get per diem | Refresh() / LookUp() | GetPerDiemRates |
| convert | rule | Validation rule | costCenter - "Cost center codes start with CC." | Power Fx validation (form Valid / Notify) | `Not(StartsWith(costCenter, "CC"))` |
| convert | rule | Validation rule | departDate - "Departure cannot be in the past." | Power Fx validation (form Valid / Notify) | `departDate < Today()` |
| convert | rule | Validation rule | destination - "Destination is required." | Power Fx validation (form Valid / Notify) | `IsBlank(destination)` |
| convert | rule | Validation rule | expenses - "Add at least one estimated expense." | Power Fx validation (form Valid / Notify) | `CountRows(expenses) = 0` |
| convert | rule | Action rule: set a field's value | ruleSet_total / Flag high-cost trips | UpdateContext / Set / Patch | `If(Sum(expenses, amount) > 5000, Set(needsVpApproval, "true"))` |

Counts by category: control 13, data connection 3, form feature 2, rule 9

## Build notes

- **Multiple views** -> Multiple screens: One screen per view; keep navigation rules.
- **Text box** -> Text input: Bind Default to ThisItem.<column>; use Mode = TextMode.MultiLine for multi-line text.
- **Date picker** -> Date picker: Watch time zones: SharePoint stores UTC; set the column's display format explicitly.
- **Drop-down list (static values)** -> Dropdown / Combo box on a Choice column: Move static values into a Choice column so the app and the list share one source.
- **Repeating table** -> Gallery over a child SharePoint list or a collection: Store rows in a child list keyed to the parent item; save with Patch/ForAll after the parent is created.
- **Calculated value** -> Label with a Power Fx formula: Rewrite the XPath expression in Power Fx; see the translated formula in the report.
- **Button** -> Button: Move its rule actions into OnSelect.
- **Section** -> Container: Use containers to group fields and drive Visible.
- **Formatting rule: disable control** -> DisplayMode property: DisplayMode = If(<condition>, DisplayMode.Disabled, DisplayMode.Edit).
- **Rich text box** -> Rich text editor: Store in a SharePoint 'Multiple lines of text' column with enhanced rich text.
- **Data connection: SOAP web service** -> Custom connector or Power Automate HTTP flow: Decide who owns the service, how it authenticates, and whether premium licensing is approved.
- **Data connection: XML file** -> SharePoint list or Excel table: Move the reference data into a list.
- **Submit to a SharePoint form library (XML)** -> SharePoint list with columns + SubmitForm: Form libraries are InfoPath-only. Promote the XML fields to list columns and migrate the existing data.
- **Validation rule** -> Power Fx validation (form Valid / Notify): The formula is the error condition: when it is true, block submit and show the message next to the field.
- **Action rule: set a field's value** -> UpdateContext / Set / Patch: Prefer setting the control's Default or Update over imperative Set where possible.
- **Action rule: set a field's value - expression needs manual rewrite** -> Power Fx (manual): Rewrite by hand; the original expression is in the report.
- **Code-behind (FormCode.dll)** -> Power Fx, Power Automate, or a plug-in: Read the code: business logic must be re-homed and reviewed. Never migrate it blind.

---
Effort points are relative sizing (convert 1, remediate 3, redesign 5, escalate 8), not hours. Calibrate tiers against your team's delivered forms.
