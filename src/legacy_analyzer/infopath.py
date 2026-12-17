"""Read an InfoPath form template (.xsn, or a folder of its extracted files) into a migration report.

An .xsn is a Microsoft cabinet (CAB) archive. The files that matter are:
  manifest.xsf   - views, data connections, rules, validation, submit settings, code and signatures
  myschema.xsd   - the main data source (the form's fields)
  *.xsl          - one per view; holds the controls (xd:xctname) and conditional formatting
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree.ElementTree import Element

from cabarchive import CabArchive

from .models import FieldInfo, Report, infopath_finding
from .powerfx import translate
from .xmlutil import attr, find_all, local, parent_map, parse_bytes

# ContactSelector is an ActiveX control, so the view names it by class id instead of a friendly name.
CONTROL_IDS = {"{61e40d31-993d-4777-8fa0-19ca59b6d0bb}": "ContactSelector"}
KNOWN_CONTROLS = {
    "PlainText",
    "RichText",
    "DTPicker",
    "dropdown",
    "CheckBox",
    "OptionButton",
    "ListBox",
    "ContactSelector",
    "ExpressionBox",
    "Button",
    "RepeatingTable",
    "RepeatingSection",
    "FileAttachment",
    "InkPicture",
    "Section",
}
# Rule actions in manifest.xsf. Anything else inside a rule is reported as a warning.
ACTIONS = {
    "assignmentAction",
    "queryAction",
    "switchViewAction",
    "submitAction",
    "dialogBoxMessageAction",
    "closeDocumentAction",
    "openNewDocumentAction",
}
READ_ADAPTERS = {
    "sharepointListAdapter",
    "sharepointListAdapterRW",
    "webServiceAdapter",
    "adoAdapter",
    "xmlFileAdapter",
}
SUBMIT_ADAPTERS = {"davAdapter", "emailAdapter", "sharepointListAdapterRW", "webServiceAdapter", "adoAdapter"}


def load_files(path: Path) -> dict[str, bytes]:
    """Return {lower-case file name: bytes} from an .xsn or an extracted folder."""
    if path.is_dir():
        return {p.name.lower(): p.read_bytes() for p in path.iterdir() if p.is_file()}
    data = path.read_bytes()
    if not data.startswith(b"MSCF"):
        raise ValueError(f"{path.name} is not a CAB archive (an .xsn should start with 'MSCF')")
    return {name.lower(): f.buf for name, f in CabArchive(data).items()}


def analyze_form(path: str | Path) -> Report:
    path = Path(path)
    files = load_files(path)
    if "manifest.xsf" not in files:
        raise ValueError(f"{path.name}: no manifest.xsf found; is this an InfoPath form template?")
    manifest = parse_bytes(files["manifest.xsf"])
    name = attr(manifest, "name") or path.stem
    report = Report(kind="InfoPath form", name=_friendly(name, path), source=path.name)

    _schema(files, report)
    _views(manifest, files, report)
    _connections(manifest, report)
    _validation(manifest, report)
    _rules(manifest, report)
    _form_features(manifest, files, report)
    return report


def _friendly(name: str, path: Path) -> str:
    # InfoPath stores names like "urn:schemas-microsoft-com:office:infopath:LeaveRequest:-myXSD-2014..."
    parts = [
        p
        for p in name.split(":")
        if p and not p.startswith("-my") and p not in {"urn", "schemas-microsoft-com", "office", "infopath"}
    ]
    return parts[0] if parts else path.stem


# ---------------------------------------------------------------- main data source
def _schema(files: dict[str, bytes], report: Report) -> None:
    """Inventory the fields. InfoPath declares each node globally and composes groups with ref=, and marks
    'Cannot be blank' fields with a required* type (e.g. my:requiredString)."""
    xsd_name = next((n for n in sorted(files) if n.endswith(".xsd") and n.startswith("myschema")), None)
    if not xsd_name:
        report.warnings.append("No myschema.xsd: field inventory skipped.")
        return
    root = parse_bytes(files[xsd_name])
    elements = {attr(e, "name"): e for e in root if local(e.tag) == "element" and attr(e, "name")}

    def child_refs(el: Element) -> list[Element]:
        for ctype in (c for c in el if local(c.tag) == "complexType"):
            for container in (c for c in ctype if local(c.tag) in {"sequence", "all", "choice"}):
                return [c for c in container if local(c.tag) == "element"]
        return []

    def walk(el: Element, group: str, repeating: bool, depth: int = 0) -> None:
        for ref in child_refs(el):
            name = attr(ref, "ref").split(":")[-1] or attr(ref, "name")
            target = elements.get(name, ref)
            repeats = repeating or attr(ref, "maxOccurs") == "unbounded"
            if child_refs(target) and depth < 20:
                walk(target, name, repeats, depth + 1)
            else:
                xsd_type = (attr(target, "type") or "string").split(":")[-1]
                report.fields.append(FieldInfo(name, xsd_type, xsd_type.lower().startswith("required"), repeats, group))

    top = elements.get("myFields")
    if top is None and elements:
        top = next(iter(elements.values()))
    if top is not None:
        walk(top, "", False)


# ---------------------------------------------------------------- views and controls
def _views(manifest: Element, files: dict[str, bytes], report: Report) -> None:
    views = list(find_all(manifest, "view"))
    report.views = [attr(v, "name") for v in views]
    if len(views) > 1:
        report.findings.append(infopath_finding("multipleViews", "form feature", detail=", ".join(report.views)))
    for view in views:
        if attr(view, "printView") == "yes" or any(local(c.tag) == "printSettings" for c in view.iter()):
            # A print view only re-renders data; its controls are rebuilt as a document template, not screens.
            report.findings.append(infopath_finding("printView", "form feature", location=attr(view, "name")))
            continue
        pane = next(find_all(view, "mainpane"), None)
        xsl_name = attr(pane, "transform").lower() if pane is not None else ""
        if xsl_name not in files:
            report.warnings.append(f"View '{attr(view, 'name')}': transform {xsl_name or '(none)'} not found.")
            continue
        _controls(parse_bytes(files[xsl_name]), attr(view, "name"), report)


def _controls(xsl: Element, view: str, report: Report) -> None:
    parents = parent_map(xsl)
    for el in xsl.iter():
        if not isinstance(el.tag, str):
            continue
        ctl = attr(el, "xctname")
        if ctl:
            ctl = CONTROL_IDS.get(ctl.lower(), ctl)
            binding = attr(el, "binding")
            where = f"{view} / {binding.split(':')[-1] or attr(el, 'CtrlId') or ctl}"
            if ctl == "dropdown" and any("GetDOM" in attr(x, "select") for x in el.iter()):
                report.findings.append(infopath_finding("dropdown_lookup", "control", location=where))
            elif ctl == "ExpressionBox":
                t = translate(binding)
                where = f"{view} / {attr(el, 'CtrlId') or 'expression'}"
                report.findings.append(
                    infopath_finding(
                        "ExpressionBox",
                        "control",
                        location=where,
                        detail=binding if t.formula is None else "",
                        power_fx=f"Text: {t.formula}" if t.formula else None,
                    )
                )
            elif ctl in KNOWN_CONTROLS:
                detail = attr(el, "value") if ctl == "Button" else ""
                report.findings.append(infopath_finding(ctl, "control", location=where, detail=detail))
            else:
                report.warnings.append(f"Unrecognized control '{ctl}' at {where}: review manually.")

        # Conditional formatting: <xsl:if test="..."><xsl:attribute name="style">DISPLAY: none</...>
        if local(el.tag) == "attribute" and attr(el, "name") in {"style", "xd:disableEditing"}:
            text = "".join(el.itertext())
            hide = attr(el, "name") == "style" and "display: none" in text.lower()
            disable = attr(el, "name") == "xd:disableEditing"
            if not (hide or disable):
                continue
            cond, owner = _enclosing_test(el, parents)
            if cond is None:
                continue
            field = (attr(owner, "binding").split(":")[-1] or attr(owner, "CtrlId")) if owner is not None else ""
            t = translate(cond, attr(owner, "binding") if owner is not None else None)
            key = "formatting_hide" if hide else "formatting_disable"
            _rule_finding(report, key, "rule", f"{view} / {field or 'section'}", cond, t)


def _enclosing_test(el: Element, parents: dict[Element, Element]) -> tuple[str | None, Element | None]:
    cond, owner, node = None, None, el
    while node in parents:
        node = parents[node]
        if cond is None and local(node.tag) in {"if", "when"} and attr(node, "test"):
            cond = attr(node, "test")
        if owner is None and attr(node, "xctname"):
            owner = node
        if cond is not None and owner is not None:
            break
    return cond, owner


def _rule_finding(report: Report, key: str, category: str, location: str, expr: str, t) -> None:
    if t.formula is None:
        f = infopath_finding("formulaUntranslated", category, location=location, detail=f"{expr}  ({t.reason})")
        f.legacy = f"{infopath_finding(key, category).legacy} - expression needs manual rewrite"
        report.findings.append(f)
    else:
        formula = {
            "formatting_hide": f"Visible: !({t.formula})",
            "formatting_disable": f"DisplayMode: If({t.formula}, DisplayMode.Disabled, DisplayMode.Edit)",
        }.get(key, t.formula)
        report.findings.append(infopath_finding(key, category, location=location, detail=expr, power_fx=formula))


# ---------------------------------------------------------------- data connections
def _connections(manifest: Element, report: Report) -> None:
    for obj in find_all(manifest, "dataObject"):
        name = attr(obj, "name")
        for adapter in obj.iter():
            kind = local(adapter.tag) if isinstance(adapter.tag, str) else ""
            if kind in READ_ADAPTERS:
                report.connections.append(f"{name} ({kind})")
                report.findings.append(
                    infopath_finding(kind, "data connection", location=name, detail=_adapter_detail(adapter))
                )
    adapters = next(find_all(manifest, "dataAdapters"), None)
    for adapter in adapters if adapters is not None else []:
        kind = local(adapter.tag)
        name = attr(adapter, "name") or kind
        if kind in SUBMIT_ADAPTERS:
            report.connections.append(f"{name} ({kind}, submit)")
            report.findings.append(
                infopath_finding(kind, "data connection", location=name, detail=_adapter_detail(adapter))
            )
        else:
            report.warnings.append(f"Unrecognized data adapter '{kind}' ({name}): review manually.")


def _adapter_detail(adapter: Element) -> str:
    keep = (
        "stringValue",
        "siteUrl",
        "sharePointListID",
        "wsdlUrl",
        "serviceUrl",
        "name",
        "connectionString",
        "commandText",
        "url",
    )
    parts = []
    for el in adapter.iter():
        if local(el.tag) in {"to", "cc", "subject", "fileName"} and attr(el, "value"):
            parts.append(f"{local(el.tag)}={attr(el, 'value')}")
            continue
        for k in keep:
            v = attr(el, k)
            if not v or (k == "name" and local(el.tag) != "operation"):
                continue
            if k == "connectionString":  # never copy credentials into a report
                v = re.sub(r"(?i)(password|pwd)=[^;]*", r"\1=***", v)
            parts.append(f"{local(el.tag) if k == 'stringValue' else k}={v}")
    return "; ".join(dict.fromkeys(parts))


# ---------------------------------------------------------------- validation and rules
def _validation(manifest: Element, report: Report) -> None:
    for cond in find_all(manifest, "errorCondition"):
        field = attr(cond, "match")
        expr = attr(cond, "expression")
        msg = next((attr(m, "shortMessage") or (m.text or "") for m in cond if local(m.tag) == "errorMessage"), "")
        ctx = field if attr(cond, "expressionContext", ".") == "." else None
        t = translate(expr, ctx)
        loc = f"{field.split('/')[-1].split(':')[-1]}" + (f' - "{msg.strip()}"' if msg.strip() else "")
        _rule_finding(report, "validation", "rule", loc, expr, t)


def _rules(manifest: Element, report: Report) -> None:
    for rule_set in find_all(manifest, "ruleSet"):
        set_name = attr(rule_set, "name")
        for rule in rule_set:
            if local(rule.tag) != "rule":
                continue
            loc = f"{set_name} / {attr(rule, 'caption') or 'rule'}"
            condition = None
            if attr(rule, "condition"):
                t = translate(attr(rule, "condition"))
                condition = t.formula
                if t.formula is None:
                    report.findings.append(
                        infopath_finding(
                            "formulaUntranslated",
                            "rule",
                            location=f"{loc} (condition)",
                            detail=f"{attr(rule, 'condition')}  ({t.reason})",
                        )
                    )
            for action in rule:
                kind = local(action.tag)
                if kind not in ACTIONS:
                    report.warnings.append(f"Rule '{loc}': unrecognized action '{kind}'.")
                    continue
                detail = _action_detail(action)
                power_fx = None
                if kind == "assignmentAction":
                    t = translate(attr(action, "expression"))
                    if t.formula is None:
                        _rule_finding(report, kind, "rule", loc, detail, t)
                        continue
                    power_fx = f"Set({attr(action, 'targetField').split(':')[-1]}, {t.formula})"
                    if condition:
                        power_fx = f"If({condition}, {power_fx})"
                report.findings.append(infopath_finding(kind, "rule", location=loc, detail=detail, power_fx=power_fx))


def _action_detail(action: Element) -> str:
    kind = local(action.tag)
    if kind == "assignmentAction":
        return f"{attr(action, 'targetField')} = {attr(action, 'expression')}"
    if kind in {"queryAction", "submitAction"}:
        return attr(action, "adapter")
    if kind == "switchViewAction":
        return attr(action, "view")
    if kind == "dialogBoxMessageAction":
        return (action.text or "").strip()
    return ""


# ---------------------------------------------------------------- form-level features
def _form_features(manifest: Element, files: dict[str, bytes], report: Report) -> None:
    code = [n for n in files if n.endswith(".dll") or n.endswith(".js") or n.endswith(".vbs")]
    code_el = next(
        (e for e in manifest.iter() if isinstance(e.tag, str) and local(e.tag) in {"managedCode", "script", "scripts"}),
        None,
    )
    if code or code_el is not None:
        detail = ", ".join(code) or attr(code_el, "language") or attr(code_el, "src") or "declared in manifest"
        report.findings.append(infopath_finding("managedCode", "form feature", detail=detail))
    if next(find_all(manifest, "documentSignatures"), None) is not None:
        report.findings.append(infopath_finding("digitalSignature", "form feature"))
    roles = [attr(r, "name") for r in find_all(manifest, "role")]
    if roles:
        report.findings.append(infopath_finding("userRoles", "form feature", detail=", ".join(roles)))
