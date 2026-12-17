# Conversion report: expense-routing-2013

*SharePoint Designer 2013 workflow* - source `expense-routing-2013.xaml`

| Effort points | Complexity | Suggested wave | Convert | Remediate | Redesign | Escalate |
|---:|---|---:|---:|---:|---:|---:|
| 26 | Medium | 3 | 4 | 3 | 1 | 1 |

## Decisions needed before build

- **Unrecognized activity** (Stage: Submitted): Not in the catalog; add a pattern once decided.

## Conversion plan

Sorted by disposition: items that need a decision or redesign come first.

| Disposition | Category | Legacy feature | Where | Modern target | Power Fx / detail |
|---|---|---|---|---|---|
| escalate | workflow action | Unrecognized activity | Stage: Submitted | Review manually | RunTimeTransform |
| redesign | workflow action | Stages (state machine) | (workflow) | Separate flows per stage or a Switch on a status column |  |
| remediate | workflow action | Log to history list | Stage: Submitted | Create item in a log list | Message=Expense submitted |
| remediate | workflow action | Assign a task | Stage: Submitted | Start and wait for an approval | AssignedTo=Finance Approvers; TaskTitle=Review expense |
| remediate | workflow action | Call HTTP web service | Stage: Submitted | HTTP action (premium) or a custom connector | Url=https://erp.contoso.local/api/expenses; Method=POST |
| convert | workflow action | Lookup list item | Stage: Submitted | Get item / Get items | ListId={CostCenters} |
| convert | workflow action | Condition (If/Else) | Stage: Submitted | Condition |  |
| convert | workflow action | Update list item | Stage: Submitted | Update item (SharePoint) | ListId={Expenses} |
| convert | workflow action | Send an email | Stage: Submitted | Send an email (V2) | Subject=Your expense was processed |

Counts by category: workflow action 9

## Build notes

- **Stages (state machine)** -> Separate flows per stage or a Switch on a status column: Stage-based workflows don't map 1:1; model the state as a column and drive it with events.
- **Call HTTP web service** -> HTTP action (premium) or a custom connector: Premium licensing; store endpoints in environment variables and secrets in Key Vault.
- **Unrecognized activity** -> Review manually: Not in the catalog; add a pattern once decided.

---
Effort points are relative sizing (convert 1, remediate 3, redesign 5, escalate 8), not hours. Calibrate tiers against your team's delivered forms.
