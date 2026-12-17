"""Scan a folder of exported forms and workflows and plan migration waves."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .infopath import analyze_form
from .models import Report
from .workflows import analyze_workflow


def discover(root: Path) -> list[Path]:
    found: list[Path] = []
    for p in sorted(root.rglob("*")):
        is_export = p.is_file() and p.suffix.lower() in {".xsn", ".xoml", ".xaml"}
        if is_export or (p.is_dir() and (p / "manifest.xsf").exists()):
            found.append(p)
    return found


def analyze_path(p: Path) -> Report:
    if p.is_dir() or p.suffix.lower() == ".xsn":
        return analyze_form(p)
    return analyze_workflow(p)


def scan(root: str | Path) -> tuple[list[Report], list[tuple[Path, str]]]:
    reports, errors = [], []
    for p in discover(Path(root)):
        try:
            reports.append(analyze_path(p))
        except Exception as exc:  # one broken export must not stop the inventory
            errors.append((p, str(exc)))
    return reports, errors


COLUMNS = [
    "name",
    "kind",
    "source",
    "wave",
    "tier",
    "points",
    "convert",
    "remediate",
    "redesign",
    "escalate",
    "fields",
    "connections",
]


def to_csv(reports: list[Report]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in sorted(reports, key=lambda r: (r.wave, r.points, r.name)):
        w.writerow(
            [
                r.name,
                r.kind,
                r.source,
                r.wave,
                r.tier,
                r.points,
                r.count("convert"),
                r.count("remediate"),
                r.count("redesign"),
                r.count("escalate"),
                len(r.fields),
                len(r.connections),
            ]
        )
    return buf.getvalue()


def to_markdown(reports: list[Report], errors: list[tuple[Path, str]]) -> str:
    out = [
        "# Migration portfolio",
        "",
        f"{len(reports)} items analyzed" + (f", {len(errors)} could not be read" if errors else "") + ".",
        "",
    ]
    for wave in (1, 2, 3):
        items = sorted((r for r in reports if r.wave == wave), key=lambda r: r.points)
        label = {1: "quick wins", 2: "standard", 3: "complex or blocked on a decision"}[wave]
        out += [f"## Wave {wave} - {label} ({len(items)})", ""]
        if items:
            out += ["| Item | Type | Tier | Points | Escalations |", "|---|---|---|---:|---:|"]
            out += [f"| {r.name} | {r.kind} | {r.tier} | {r.points} | {r.count('escalate')} |" for r in items]
        out.append("")
    if errors:
        out += ["## Could not analyze", ""] + [f"- `{p.name}`: {e}" for p, e in errors] + [""]
    return "\n".join(out)
