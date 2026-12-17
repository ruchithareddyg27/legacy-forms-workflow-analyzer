# Conversion report: PurchaseRequest

*InfoPath form* - source `purchase-request.xsn`

| Effort points | Complexity | Suggested wave | Convert | Remediate | Redesign | Escalate |
|---:|---|---:|---:|---:|---:|---:|
| 38 | Medium | 3 | 11 | 3 | 2 | 1 |

## Decisions needed before build

- **Digital signatures**: Legal requirement: agree the replacement with the business owner and records management.

## Data

6 fields (2 required, 0 in repeating groups).

| Field | Type | Required | Repeating group |
|---|---|---|---|
| requesterEmail | requiredString | yes |  |
| vendor | requiredString | yes |  |
| total | double |  |  |
| quoteFile | base64Binary |  |  |
| approverSignature | base64Binary |  |  |
| approverComments | string |  |  |

**Views:** Request, Print

**Data connections:**

- Vendors (adoAdapter)
- Email Submit (emailAdapter, submit)

## Conversion plan

Sorted by disposition: items that need a decision or redesign come first.

| Disposition | Category | Legacy feature | Where | Modern target | Power Fx / detail |
|---|---|---|---|---|---|
| escalate | form feature | Digital signatures |  | Approval history or an e-signature service |  |
| redesign | control | Ink / signature picture | Request / approverSignature | Pen input saved as an image |  |
| redesign | form feature | Print view | Print | Power Automate to Word/PDF template |  |
| remediate | control | File attachment | Request / quoteFile | Attachments control on a SharePoint list form |  |
| remediate | data connection | Data connection: database (ADO) | Vendors | SQL Server connector (premium) or Dataverse | connectionString=Provider=SQLOLEDB.1;Data Source=SQLPROD01;Initial Catalog=Procurement;User ID=ipuser;Password=***; commandText=select VendorId, VendorName from dbo.Vendors where Active = 1 |
| remediate | form feature | User roles |  | Role checks with User() and SharePoint groups or Dataverse security roles | Requester, Approver |
| convert | control | Section | Request / CTRL5 | Container |  |
| convert | control | Text box | Request / approverComments | Text input |  |
| convert | control | Text box | Request / requesterEmail | Text input |  |
| convert | control | Text box | Request / total | Text input |  |
| convert | control | Drop-down list fed by a data connection | Request / vendor | Combo box with Choices() or a lookup source |  |
| convert | data connection | Submit by email | Email Submit | Power Automate 'Send an email (V2)' or Office365Outlook.SendEmailV2 | to=procurement@contoso.com; subject=concat("Purchase request: ", my:vendor) |
| convert | form feature | Multiple views |  | Multiple screens | Request, Print |
| convert | rule | Formatting rule: hide control | Request / CTRL5 | Visible property | `Visible: !(total < 10000)` |
| convert | rule | Validation rule | quoteFile - "Attach a quote for purchases of $10,000 or more." | Power Fx validation (form Valid / Notify) | `total >= 10000 && IsBlank(quoteFile)` |
| convert | rule | Validation rule | requesterEmail - "Enter a valid email." | Power Fx validation (form Valid / Notify) | `Not("@" in requesterEmail)` |
| convert | rule | Validation rule | vendor - "Choose a vendor." | Power Fx validation (form Valid / Notify) | `IsBlank(vendor)` |

Counts by category: control 7, data connection 2, form feature 4, rule 4

## Build notes

- **Multiple views** -> Multiple screens: One screen per view; keep navigation rules.
- **Text box** -> Text input: Bind Default to ThisItem.<column>; use Mode = TextMode.MultiLine for multi-line text.
- **Drop-down list fed by a data connection** -> Combo box with Choices() or a lookup source: Use Choices([@List].Column) or Filter() over the source list; check delegation if the list is large.
- **File attachment** -> Attachments control on a SharePoint list form: The Attachments control only works inside an Edit form bound to a SharePoint list; plan for size limits.
- **Section** -> Container: Use containers to group fields and drive Visible.
- **Formatting rule: hide control** -> Visible property: Hide when the condition is true, so Visible is its negation.
- **Ink / signature picture** -> Pen input saved as an image: Store the pen image in a library; it is not a legal digital signature.
- **Print view** -> Power Automate to Word/PDF template: Generate the printable document from a template.
- **Data connection: database (ADO)** -> SQL Server connector (premium) or Dataverse: Needs premium licensing and a gateway for on-premises SQL; confirm with the platform team.
- **Validation rule** -> Power Fx validation (form Valid / Notify): The formula is the error condition: when it is true, block submit and show the message next to the field.
- **Digital signatures** -> Approval history or an e-signature service: Legal requirement: agree the replacement with the business owner and records management.

---
Effort points are relative sizing (convert 1, remediate 3, redesign 5, escalate 8), not hours. Calibrate tiers against your team's delivered forms.
