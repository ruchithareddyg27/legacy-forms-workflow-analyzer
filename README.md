# Legacy Forms & Workflow Analyzer

[![CI](https://github.com/ruchithareddyg27/legacy-forms-workflow-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/ruchithareddyg27/legacy-forms-workflow-analyzer/actions/workflows/ci.yml)

A command-line tool for planning the move from **InfoPath forms** and **SharePoint Designer workflows** to
**Power Apps** and **Power Automate**. It reads the legacy files, lists everything they contain, and turns each
item into a conversion decision before anyone starts building.

SharePoint Online removed SharePoint 2013 workflows on April 2, 2026 (2010 workflows were retired earlier). After
that date, the only way to see an existing workflow is as raw XML, which is exactly what this tool reads. InfoPath
forms are on the same path. Most teams don't fail on the build itself. They fail on the discovery: a hidden validation rule, a SOAP
call nobody documented, code-behind in a DLL, or a workflow that impersonates a service account. This tool surfaces
those items for every form at once.

## What it does

For each **InfoPath form template** (`.xsn`, or a folder of its extracted files) it reads:

| Part | Source | Example findings |
|---|---|---|
| Fields | `myschema.xsd` | required fields, types, repeating groups |
| Controls | view `.xsl` files | text boxes, people pickers, lookup drop-downs, repeating tables, attachments, ink |
| Validation and formatting rules | `manifest.xsf` and views | translated to **Power Fx** where safe, otherwise flagged for manual rewrite |
| Action rules | `manifest.xsf` | set value, query, submit, switch view, show a message |
| Data connections | `manifest.xsf` | SharePoint lists, SOAP web services, SQL (ADO), XML files, form-library and email submit |
| Form features | `manifest.xsf` and package | code-behind, digital signatures, user roles, print views, multiple views |

For each **SharePoint Designer workflow**, it walks the activity tree. That covers 2010 workflows (`.xoml`) and 2013
workflows (`.xaml`), including emails, conditions, list updates, lookups, tasks, waits, HTTP calls, stages and
impersonation steps.

Every finding gets one **disposition** from a single catalog:

| Disposition | Meaning | Effort points |
|---|---|---:|
| convert | Direct equivalent: rebuild as described | 1 |
| remediate | An equivalent exists but needs rework (formula, control, licensing) | 3 |
| redesign | The pattern isn't supported, so a modern pattern replaces it | 5 |
| escalate | Needs an architecture or business decision before build | 8 |

Each finding also includes the Power Apps or Power Automate target and the build guidance. All patterns are listed in
[docs/conversion-patterns.md](docs/conversion-patterns.md), which is generated from the catalog.

## Quick start

```bash
pip install -e ".[dev]"

# one form or workflow -> Markdown (or --format json)
legacy-analyzer analyze samples/forms/travel-request.xsn

# a whole folder -> portfolio.csv, portfolio.md, and one report per item
legacy-analyzer portfolio path/to/exports -o reports/
```

## Example output

These are the real results for the synthetic samples in this repo ([full reports](examples/)):

| Item | Type | Tier | Points | Escalations | Wave |
|---|---|---|---:|---:|---:|
| LeaveRequest | InfoPath form | Simple | 18 | 0 | 1 |
| expense-routing-2013 | SharePoint Designer 2013 workflow | Medium | 26 | 1 | 3 |
| leave-approval-2010 | SharePoint Designer 2010 workflow | Medium | 30 | 1 | 3 |
| PurchaseRequest | InfoPath form | Medium | 38 | 1 | 3 |
| TravelRequest | InfoPath form | Complex | 53 | 2 | 3 |

Excerpt from [the travel request report](examples/travel-request.md):

| Disposition | Legacy feature | Modern target | Power Fx / detail |
|---|---|---|---|
| escalate | Data connection: SOAP web service | Custom connector or Power Automate HTTP flow | wsdlUrl=https://finance.contoso.local/rates.asmx?WSDL; ... |
| escalate | Code-behind (FormCode.dll) | Power Fx, Power Automate, or a plug-in | travelrequest.dll |
| redesign | Submit to a SharePoint form library (XML) | SharePoint list with columns + SubmitForm | folderURL=https://contoso.sharepoint.com/sites/finance/TravelRequests |
| remediate | Repeating table | Gallery over a child SharePoint list or a collection | |
| convert | Validation rule | Power Fx validation | `Not(StartsWith(costCenter, "CC"))` |
| convert | Action rule: set a field's value | UpdateContext / Set / Patch | `If(Sum(expenses, amount) > 5000, Set(needsVpApproval, "true"))` |
| convert | Formatting rule: disable control | DisplayMode property | `DisplayMode: If(needsVpApproval = "true" && costCenter = "CC100", DisplayMode.Disabled, DisplayMode.Edit)` |

## XPath to Power Fx

InfoPath rules are written in XPath. The translator handles the forms that come up in most business forms:

| InfoPath (XPath) | Power Fx |
|---|---|
| `. = ""` | `IsBlank(field)` |
| `string-length(.) > 500` | `Len(field) > 500` |
| `my:endDate < my:startDate` | `endDate < startDate` |
| `my:startDate < today()` | `startDate < Today()` |
| `count(my:expenses/my:expense) = 0` | `CountRows(expenses) = 0` |
| `sum(my:expenses/my:expense/my:amount)` | `Sum(expenses, amount)` |
| `contains(my:email, "@")` | `"@" in email` |
| `xdUser:get-UserName()` | `User().FullName` |

Anything outside that set isn't guessed. The translator marks it **remediate** and keeps the original expression in
the report: `translate()`, `substring-*`, predicates, parent paths and `xdMath:Eval` all fall into this group. A wrong
formula that compiles is worse than a flagged one.

## Design notes

- **Safe parsing.** Legacy exports are untrusted input, so XML goes through `defusedxml`, which blocks entity-expansion
  attacks (there is a test for this). Database passwords in connection strings are masked in reports.
- **One catalog.** The analyzer, the reports and the docs all read from `catalog.py`. A test fails if the docs drift.
- **Unknowns are loud.** An unrecognized control, adapter or workflow activity becomes a warning or an *escalate*
  finding. It is never dropped silently.
- **Relative sizing.** Effort points and tiers are for ranking and wave planning, not hour estimates. Calibrate the
  thresholds in `models.py` against forms your team has delivered.

## Project layout

```
src/legacy_analyzer/
  catalog.py     conversion patterns (single source of truth)
  infopath.py    .xsn / manifest.xsf / myschema.xsd / view XSL parsing
  workflows.py   SharePoint Designer 2010 (.xoml) and 2013 (.xaml) parsing
  powerfx.py     XPath -> Power Fx translation
  report.py      Markdown and JSON reports
  portfolio.py   folder scan, CSV, wave plan
  cli.py
samples/         synthetic forms (source folders + packaged .xsn) and workflows
scripts/         build_samples.py (packages .xsn), gen_docs.py
tests/           pytest suite
examples/        generated reports for the samples
```

## About the samples

The forms and workflows in `samples/` are **synthetic**. They were written by hand to follow the InfoPath and
SharePoint Designer file formats and to exercise the analyzer, and they don't come from any real organization. They
are simplified: real exports contain many more attributes, which the parser ignores. Run the tool on your own
exports and add catalog patterns for anything it reports as unrecognized.

## Related

- [infopath-to-powerapps-leave-request](https://github.com/ruchithareddyg27/infopath-to-powerapps-leave-request):
  rebuilds the leave request form from this analysis in Power Apps and Power Automate
- [power-platform-alm-pipeline](https://github.com/ruchithareddyg27/power-platform-alm-pipeline): solution
  deployment across dev, test and prod

## License

MIT
