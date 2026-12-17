"""Translate common InfoPath XPath conditions into Power Fx.

InfoPath rules are XPath 1.0 with a few Microsoft extensions. Most real-world rules use a small subset (comparisons,
blank checks, string length, dates, counts and sums), and those translate mechanically. Anything outside that subset
is returned as untranslated, so a developer rewrites it by hand instead of trusting a half-converted formula.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Translation:
    source: str
    formula: str | None  # None when the expression could not be translated safely
    reason: str = ""


def _name(path: str, context: str | None) -> str:
    """my:group/my:fieldName -> fieldName; '.' -> the field the rule is on."""
    path = path.strip()
    if path == ".":
        return _name(context, None) if context else "ThisField"
    last = path.rstrip("/").split("/")[-1]
    return last.split(":")[-1].lstrip("@")


_PATH = r"(?:\.\.?/)*(?:\.|(?:[\w-]+:)?[\w-]+(?:/(?:[\w-]+:)?[\w-]+)*)"
_LIT = r"\"[^\"]*\"|'[^']*'|-?\d+(?:\.\d+)?"


def translate(expr: str, context: str | None = None) -> Translation:
    src = expr.strip()
    out = src

    def lit(s: str) -> str:
        return '"' + s[1:-1] + '"' if s[0] in "'\"" else s

    rules: list[tuple[str, object]] = [
        # Microsoft extension functions
        (r"xdUser:get-UserName\(\)", "User().FullName"),
        (r"xdUser:get-UserName\(\)", "User().FullName"),
        (r"xdDate:Today\(\)|today\(\)", "Today()"),
        (r"xdDate:Now\(\)|now\(\)", "Now()"),
        # functions over paths
        (rf"string-length\(({_PATH})\)", lambda m: f"Len({_name(m[1], context)})"),
        (
            rf"count\(({_PATH})\)",
            lambda m: f"CountRows({_name(m[1].rsplit('/', 1)[0] if '/' in m[1] else m[1], context)})",
        ),
        (
            rf"sum\(({_PATH})\)",
            lambda m: (
                f"Sum({_name(m[1].rsplit('/', 2)[0], context)}, {_name(m[1], context)})"
                if m[1].count("/") >= 2
                else f"Sum({_name(m[1], context)})"
            ),
        ),
        (rf"contains\(({_PATH}),\s*({_LIT})\)", lambda m: f"{lit(m[2])} in {_name(m[1], context)}"),
        (rf"starts-with\(({_PATH}),\s*({_LIT})\)", lambda m: f"StartsWith({_name(m[1], context)}, {lit(m[2])})"),
        (r"not\(", "Not("),
        # blank checks
        (rf"({_PATH})\s*=\s*(?:\"\"|'')", lambda m: f"IsBlank({_name(m[1], context)})"),
        (rf"({_PATH})\s*!=\s*(?:\"\"|'')", lambda m: f"!IsBlank({_name(m[1], context)})"),
        # comparisons between paths and literals / other paths
        (
            rf"({_PATH})\s*(<=|>=|!=|=|<|>)\s*({_LIT}|{_PATH})",
            lambda m: (
                f"{_name(m[1], context)} {'<>' if m[2] == '!=' else m[2]} "
                f"{lit(m[3]) if re.fullmatch(_LIT, m[3]) else _name(m[3], context)}"
            ),
        ),
        (r"\band\b", "&&"),
        (r"\bor\b", "||"),
    ]
    for pattern, repl in rules:
        out = re.sub(pattern, repl, out)  # type: ignore[arg-type]

    # Anything still looking like XPath means we didn't fully understand it.
    leftovers = re.findall(
        r"xd\w*:|[\w-]+:[\w-]+|\.\./|//|\[[^\]]*\]|substring|translate\(|normalize-space|concat\(", out
    )
    if leftovers:
        return Translation(src, None, f"unsupported XPath: {', '.join(sorted(set(leftovers)))}")
    return Translation(src, out)
