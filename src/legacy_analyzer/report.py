"""Render reports as Markdown (for people) and JSON (for tooling)."""

from __future__ import annotations

import json
from collections import Counter

from .models import Report

ORDER = {"escalate": 0, "redesign": 1, "remediate": 2, "convert": 3}


def _cell(text: str | None) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def to_json(report: Report) -> str:
    return json.dumps(report.to_dict(), indent=2)


def to_markdown(report: Report) -> str:
    out = [f"# Conversion report: {report.name}", ""]
    out += [f"*{report.kind}* - source `{report.source}`", ""]
    out += [
        "| Effort points | Complexity | Suggested wave | Convert | Remediate | Redesign | Escalate |",
        "|---:|---|---:|---:|---:|---:|---:|",
        f"| {report.points} | {report.tier} | {report.wave} | {report.count('convert')} | "
        f"{report.count('remediate')} | {report.count('redesign')} | {report.count('escalate')} |",
        "",
    ]

    decisions = [f for f in report.findings if f.disposition == "escalate"]
    if decisions:
        out += ["## Decisions needed before build", ""]
        out += [f"- **{f.legacy}**{f' ({f.location})' if f.location else ''}: {f.guidance}" for f in decisions]
        out.append("")

    if report.fields:
        req = sum(f.required for f in report.fields)
        rep = sum(f.repeating for f in report.fields)
        out += [
            "## Data",
            "",
            f"{len(report.fields)} fields ({req} required, {rep} in repeating groups).",
            "",
            "| Field | Type | Required | Repeating group |",
            "|---|---|---|---|",
        ]
        out += [
            f"| {f.name} | {f.xsd_type} | {'yes' if f.required else ''} | {f.group if f.repeating else ''} |"
            for f in report.fields
        ]
        out.append("")
    if report.views:
        out += [f"**Views:** {', '.join(report.views)}", ""]
    if report.connections:
        out += ["**Data connections:**", ""] + [f"- {c}" for c in report.connections] + [""]

    by_cat = Counter(f.category for f in report.findings)
    out += [
        "## Conversion plan",
        "",
        "Sorted by disposition: items that need a decision or redesign come first.",
        "",
        "| Disposition | Category | Legacy feature | Where | Modern target | Power Fx / detail |",
        "|---|---|---|---|---|---|",
    ]
    for f in sorted(report.findings, key=lambda f: (ORDER[f.disposition], f.category, f.location)):
        detail = f"`{_cell(f.power_fx)}`" if f.power_fx else _cell(f.detail)
        out.append(
            f"| {f.disposition} | {f.category} | {_cell(f.legacy)} | {_cell(f.location)} | "
            f"{_cell(f.target)} | {detail} |"
        )
    out += ["", "Counts by category: " + ", ".join(f"{k} {v}" for k, v in sorted(by_cat.items())), ""]

    tips = {f.pattern: f for f in report.findings if f.guidance}
    if tips:
        out += ["## Build notes", ""] + [f"- **{f.legacy}** -> {f.target}: {f.guidance}" for f in tips.values()]
        out.append("")
    if report.warnings:
        out += ["## Warnings", ""] + [f"- {w}" for w in report.warnings] + [""]
    out += [
        "---",
        "Effort points are relative sizing (convert 1, remediate 3, redesign 5, escalate 8), "
        "not hours. Calibrate tiers against your team's delivered forms.",
    ]
    return "\n".join(out) + "\n"
