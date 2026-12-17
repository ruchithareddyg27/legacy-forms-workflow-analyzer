"""Read SharePoint Designer workflows into a migration report.

SharePoint 2010 workflows (.xoml) are Windows Workflow Foundation 3 markup; SharePoint 2013 workflows (.xaml) are
Workflow Foundation 4 markup run by Workflow Manager. Both are trees of activities. We walk the tree, count each
SharePoint activity, and map it to a Power Automate action through the catalog.
"""

from __future__ import annotations

from pathlib import Path
from xml.etree.ElementTree import Element

from .catalog import SPD
from .models import Report, spd_finding
from .xmlutil import attr, local, parse_bytes

# 2013 names that mean the same thing as a catalog entry
ALIASES = {
    "Email": "SendEmail",
    "AppOnlySequence": "ImpersonationSequence",
    "GroupAssignedTask": "ApprovalProcess",
    "SetField": "SetFieldActivity",
}
# Containers and plumbing that are not business steps.
STRUCTURAL = {
    "RootWorkflowActivityWithData",
    "SequentialWorkflowActivity",
    "SequenceActivity",
    "Sequence",
    "IfElseBranchActivity",
    "Activity",
    "FlowStep",
    "FlowDecision",
    "FlowSwitch",
    "Variable",
    "InArgument",
    "OutArgument",
    "Members",
    "Property",
    "TextExpression",
    "VisualBasic",
    "WorkflowViewState",
    "Literal",
    "Reference",
    "ActivityReference",
    "Stage",
    "TransitionToStage",
    "Assign.To",
    "Assign.Value",
    "LocalVariable",
    "GetCurrentItemId",
    "ExpressionContainerValue",
    "ApplyActivation",
    "OnWorkflowActivated",
    "WorkflowParameterBinding",
    "RuleConditionReference",
    "RuleDefinitions",
    "ActivityBind",
    "ExpressionContainerReference",
    "Collection",
    "DynamicValue",
    "CompositeTaskOutcome",
    "LookupWorkflowContextProperty",
    "BuildDynamicValue",
    "GetDynamicValueProperties",
}


def analyze_workflow(path: str | Path) -> Report:
    path = Path(path)
    root = parse_bytes(path.read_bytes())
    version = "2013" if path.suffix.lower() == ".xaml" else "2010"
    report = Report(kind=f"SharePoint Designer {version} workflow", name=path.stem, source=path.name)
    _walk(root, [], report)
    if not report.findings:
        report.warnings.append("No workflow activities found: check that this is a SharePoint Designer export.")
    return report


def _walk(el: Element, steps: list[str], report: Report) -> None:
    for child in el:
        if not isinstance(child.tag, str):
            continue
        name = local(child.tag)
        if "." in child.tag.rsplit("}", 1)[-1]:  # property element such as <IfElseBranchActivity.Condition>
            _walk(child, steps, report)
            continue
        step = attr(child, "Description") or attr(child, "DisplayName")
        here = steps + [step] if name in {"SequenceActivity", "Sequence", "Stage"} and step else steps
        key = ALIASES.get(name, name)
        if name in STRUCTURAL:
            pass
        elif key in SPD and key != "unknown":
            report.findings.append(spd_finding(key, location=" > ".join(here) or "(workflow)", detail=_detail(child)))
        elif _looks_like_activity(child, name):
            report.findings.append(spd_finding("unknown", location=" > ".join(here) or "(workflow)", detail=name))
        _walk(child, here, report)


def _looks_like_activity(el: Element, name: str) -> bool:
    ns = el.tag[1:].split("}")[0] if el.tag.startswith("{") else ""
    return name.endswith("Activity") or "SharePoint" in ns


def _detail(el: Element) -> str:
    interesting = (
        "Subject",
        "To",
        "FieldName",
        "ListId",
        "Duration",
        "Url",
        "Method",
        "Message",
        "Variable",
        "AssignedTo",
        "Title",
        "TaskTitle",
    )
    parts = [f"{k}={attr(el, k)}" for k in interesting if attr(el, k)]
    return "; ".join(parts)[:200]
