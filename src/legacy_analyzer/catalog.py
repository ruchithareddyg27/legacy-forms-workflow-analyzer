"""Conversion pattern catalog: one row per legacy feature.

Each entry says what to do with the feature (the disposition), what replaces it on the Power Platform, and the
guidance a developer needs. The analyzer, the reports and docs/conversion-patterns.md all read from this table, so
there is one place to change a pattern for the whole migration factory.

Dispositions
  convert    - a direct equivalent exists; rebuild it as described
  remediate  - an equivalent exists but needs rework (formula rewrite, different control, licensing check)
  redesign   - the legacy pattern is not supported; use the modern pattern instead
  escalate   - needs an architectural or business decision before anyone builds it
"""

from __future__ import annotations

from dataclasses import dataclass

DISPOSITIONS = ("convert", "remediate", "redesign", "escalate")
# Relative effort used for sizing and wave planning. A heuristic, not an estimate: tune it with real velocity.
EFFORT_POINTS = {"convert": 1, "remediate": 3, "redesign": 5, "escalate": 8}


@dataclass(frozen=True)
class Pattern:
    key: str
    legacy: str
    disposition: str
    target: str
    guidance: str


INFOPATH: dict[str, Pattern] = {
    p.key: p
    for p in [
        # ---- controls (xd:xctname in the view XSL)
        Pattern(
            "PlainText",
            "Text box",
            "convert",
            "Text input",
            "Bind Default to ThisItem.<column>; use Mode = TextMode.MultiLine for multi-line text.",
        ),
        Pattern(
            "RichText",
            "Rich text box",
            "convert",
            "Rich text editor",
            "Store in a SharePoint 'Multiple lines of text' column with enhanced rich text.",
        ),
        Pattern(
            "DTPicker",
            "Date picker",
            "convert",
            "Date picker",
            "Watch time zones: SharePoint stores UTC; set the column's display format explicitly.",
        ),
        Pattern(
            "dropdown",
            "Drop-down list (static values)",
            "convert",
            "Dropdown / Combo box on a Choice column",
            "Move static values into a Choice column so the app and the list share one source.",
        ),
        Pattern(
            "dropdown_lookup",
            "Drop-down list fed by a data connection",
            "convert",
            "Combo box with Choices() or a lookup source",
            "Use Choices([@List].Column) or Filter() over the source list; check delegation if the list is large.",
        ),
        Pattern("CheckBox", "Check box", "convert", "Toggle / Check box", "Bind to a Yes/No column."),
        Pattern("OptionButton", "Option buttons", "convert", "Radio", "Bind to a Choice column."),
        Pattern(
            "ListBox", "List box", "convert", "List box / Combo box", "Multi-select needs a multi-value Choice column."
        ),
        Pattern(
            "ContactSelector",
            "Person/Group picker",
            "convert",
            "Combo box on a Person column",
            "Items = Office365Users.SearchUser({searchTerm: Self.SearchText}) or the column's Choices().",
        ),
        Pattern(
            "ExpressionBox",
            "Calculated value",
            "remediate",
            "Label with a Power Fx formula",
            "Rewrite the XPath expression in Power Fx; see the translated formula in the report.",
        ),
        Pattern("Button", "Button", "convert", "Button", "Move its rule actions into OnSelect."),
        Pattern(
            "RepeatingTable",
            "Repeating table",
            "remediate",
            "Gallery over a child SharePoint list or a collection",
            "Store rows in a child list keyed to the parent item; save with Patch/ForAll after the parent is created.",
        ),
        Pattern(
            "RepeatingSection",
            "Repeating section",
            "remediate",
            "Gallery over a child SharePoint list",
            "Same pattern as a repeating table; consider a separate screen for long sections.",
        ),
        Pattern(
            "FileAttachment",
            "File attachment",
            "remediate",
            "Attachments control on a SharePoint list form",
            "The Attachments control only works inside an Edit form bound to a SharePoint list; plan for size limits.",
        ),
        Pattern(
            "InkPicture",
            "Ink / signature picture",
            "redesign",
            "Pen input saved as an image",
            "Store the pen image in a library; it is not a legal digital signature.",
        ),
        Pattern("Section", "Section", "convert", "Container", "Use containers to group fields and drive Visible."),
        # ---- rules
        Pattern(
            "validation",
            "Validation rule",
            "convert",
            "Power Fx validation (form Valid / Notify)",
            "The formula is the error condition: when it is true, block submit and show the message next to the field.",
        ),
        Pattern(
            "formatting_hide",
            "Formatting rule: hide control",
            "convert",
            "Visible property",
            "Hide when the condition is true, so Visible is its negation.",
        ),
        Pattern(
            "formatting_disable",
            "Formatting rule: disable control",
            "convert",
            "DisplayMode property",
            "DisplayMode = If(<condition>, DisplayMode.Disabled, DisplayMode.Edit).",
        ),
        Pattern(
            "assignmentAction",
            "Action rule: set a field's value",
            "convert",
            "UpdateContext / Set / Patch",
            "Prefer setting the control's Default or Update over imperative Set where possible.",
        ),
        Pattern("queryAction", "Action rule: query a data connection", "convert", "Refresh() / LookUp()", ""),
        Pattern("switchViewAction", "Action rule: switch view", "convert", "Navigate() to a screen", ""),
        Pattern(
            "submitAction",
            "Action rule: submit",
            "convert",
            "SubmitForm() / Patch()",
            "Handle OnSuccess and OnFailure.",
        ),
        Pattern("dialogBoxMessageAction", "Action rule: show a message", "convert", "Notify()", ""),
        Pattern("closeDocumentAction", "Action rule: close form", "convert", "Exit() or Navigate() back", ""),
        Pattern("openNewDocumentAction", "Action rule: open a new form", "remediate", "NewForm() + Navigate()", ""),
        # ---- data connections and submit
        Pattern(
            "sharepointListAdapter",
            "Data connection: SharePoint list (read)",
            "convert",
            "SharePoint connector",
            "Add the list as a data source; mind the 500/2,000-row delegation limit.",
        ),
        Pattern(
            "sharepointListAdapterRW",
            "Data connection: SharePoint list (read/write)",
            "convert",
            "SharePoint connector + SubmitForm/Patch",
            "",
        ),
        Pattern(
            "davAdapter",
            "Submit to a SharePoint form library (XML)",
            "redesign",
            "SharePoint list with columns + SubmitForm",
            "Form libraries are InfoPath-only. Promote the XML fields to list columns and migrate the existing data.",
        ),
        Pattern(
            "webServiceAdapter",
            "Data connection: SOAP web service",
            "escalate",
            "Custom connector or Power Automate HTTP flow",
            "Decide who owns the service, how it authenticates, and whether premium licensing is approved.",
        ),
        Pattern(
            "adoAdapter",
            "Data connection: database (ADO)",
            "remediate",
            "SQL Server connector (premium) or Dataverse",
            "Needs premium licensing and a gateway for on-premises SQL; confirm with the platform team.",
        ),
        Pattern(
            "xmlFileAdapter",
            "Data connection: XML file",
            "remediate",
            "SharePoint list or Excel table",
            "Move the reference data into a list.",
        ),
        Pattern(
            "emailAdapter",
            "Submit by email",
            "convert",
            "Power Automate 'Send an email (V2)' or Office365Outlook.SendEmailV2",
            "",
        ),
        # ---- form-level features
        Pattern(
            "managedCode",
            "Code-behind (FormCode.dll)",
            "escalate",
            "Power Fx, Power Automate, or a plug-in",
            "Read the code: business logic must be re-homed and reviewed. Never migrate it blind.",
        ),
        Pattern(
            "multipleViews",
            "Multiple views",
            "convert",
            "Multiple screens",
            "One screen per view; keep navigation rules.",
        ),
        Pattern(
            "printView",
            "Print view",
            "redesign",
            "Power Automate to Word/PDF template",
            "Generate the printable document from a template.",
        ),
        Pattern(
            "digitalSignature",
            "Digital signatures",
            "escalate",
            "Approval history or an e-signature service",
            "Legal requirement: agree the replacement with the business owner and records management.",
        ),
        Pattern(
            "userRoles",
            "User roles",
            "remediate",
            "Role checks with User() and SharePoint groups or Dataverse security roles",
            "",
        ),
        Pattern(
            "formulaUntranslated",
            "Expression the translator could not convert",
            "remediate",
            "Power Fx (manual)",
            "Rewrite by hand; the original expression is in the report.",
        ),
    ]
}

SPD: dict[str, Pattern] = {
    p.key: p
    for p in [
        # SharePoint Designer 2010 activities (.xoml)
        Pattern(
            "IfElseActivity",
            "Condition (If/Else)",
            "convert",
            "Condition",
            "Rebuild the condition; branch names come from the workflow.",
        ),
        Pattern(
            "EmailActivity",
            "Send an email",
            "convert",
            "Send an email (V2)",
            "Replace lookup tokens with dynamic content.",
        ),
        Pattern(
            "LogToHistoryListActivity",
            "Log to history list",
            "remediate",
            "Create item in a log list or Dataverse table",
            "Power Automate has run history, but business-visible logging needs its own list.",
        ),
        Pattern("UpdateItemActivity", "Update list item", "convert", "Update item (SharePoint)", ""),
        Pattern("SetFieldActivity", "Set field in current item", "convert", "Update item (SharePoint)", ""),
        Pattern("CreateItemActivity", "Create list item", "convert", "Create item (SharePoint)", ""),
        Pattern("DeleteItemActivity", "Delete item", "convert", "Delete item (SharePoint)", ""),
        Pattern("SetVariableActivity", "Set workflow variable", "convert", "Initialize / Set variable", ""),
        Pattern(
            "LookupActivity",
            "Lookup from another list",
            "convert",
            "Get items with a filter query",
            "Use an OData filter, not a loop.",
        ),
        Pattern("DelayForActivity", "Pause for duration", "convert", "Delay", ""),
        Pattern("DelayUntilActivity", "Pause until date", "convert", "Delay until", ""),
        Pattern(
            "WaitForActivity",
            "Wait for field change",
            "redesign",
            "Trigger condition on 'When an item is modified' or a separate flow",
            "Long waits keep a flow running for up to 30 days; split into event-driven flows instead.",
        ),
        Pattern(
            "CollectDataTask", "Collect data from a user", "redesign", "Adaptive card or Power Apps task screen", ""
        ),
        Pattern("TodoItemTask", "Assign a to-do item", "remediate", "Planner task or approval", ""),
        Pattern(
            "ApprovalProcess",
            "Start approval process",
            "remediate",
            "Start and wait for an approval",
            "Map approver order, completion rules, and outcomes; parallel/serial settings differ.",
        ),
        Pattern("CheckOutItemActivity", "Check out item", "convert", "Check out file (SharePoint)", ""),
        Pattern("CheckInItemActivity", "Check in item", "convert", "Check in file (SharePoint)", ""),
        Pattern(
            "SetModerationStatusActivity",
            "Set content approval status",
            "convert",
            "Set content approval status (SharePoint)",
            "",
        ),
        Pattern(
            "ImpersonationSequence",
            "Impersonation step",
            "escalate",
            "Service account connection reference",
            "Decide which identity the flow runs as and who owns that connection.",
        ),
        Pattern("StopWorkflowActivity", "Stop workflow", "convert", "Terminate", ""),
        # SharePoint Designer 2013 activities (.xaml)
        Pattern("If", "Condition (If/Else)", "convert", "Condition", ""),
        Pattern(
            "Flowchart",
            "Stages (state machine)",
            "redesign",
            "Separate flows per stage or a Switch on a status column",
            "Stage-based workflows don't map 1:1; model the state as a column and drive it with events.",
        ),
        Pattern("SendEmail", "Send an email", "convert", "Send an email (V2)", ""),
        Pattern("WriteToHistory", "Log to history list", "remediate", "Create item in a log list", ""),
        Pattern("UpdateListItem", "Update list item", "convert", "Update item (SharePoint)", ""),
        Pattern("CreateListItem", "Create list item", "convert", "Create item (SharePoint)", ""),
        Pattern("LookupSPListItem", "Lookup list item", "convert", "Get item / Get items", ""),
        Pattern("SingleTask", "Assign a task", "remediate", "Start and wait for an approval", ""),
        Pattern(
            "CompositeTask",
            "Start a task process",
            "remediate",
            "Start and wait for an approval (custom responses)",
            "",
        ),
        Pattern(
            "HttpSend",
            "Call HTTP web service",
            "remediate",
            "HTTP action (premium) or a custom connector",
            "Premium licensing; store endpoints in environment variables and secrets in Key Vault.",
        ),
        Pattern("LoopN", "Loop n times", "convert", "Do until with a counter", ""),
        Pattern(
            "DoWhile",
            "Loop with condition",
            "convert",
            "Do until",
            "Invert the condition: Do until stops when it is true.",
        ),
        Pattern("Assign", "Set workflow variable", "convert", "Set variable", ""),
        Pattern("DelayFor", "Pause for duration", "convert", "Delay", ""),
        # anything else
        Pattern(
            "unknown",
            "Unrecognized activity",
            "escalate",
            "Review manually",
            "Not in the catalog; add a pattern once decided.",
        ),
    ]
}
