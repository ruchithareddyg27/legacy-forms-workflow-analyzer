from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .catalog import EFFORT_POINTS, INFOPATH, SPD, Pattern


@dataclass
class Finding:
    category: str  # control | rule | data connection | form feature | workflow action
    pattern: str  # catalog key
    legacy: str
    disposition: str
    target: str
    guidance: str
    location: str = ""  # field, view, rule set or step it was found in
    detail: str = ""  # original expression / settings
    power_fx: str | None = None

    @property
    def points(self) -> int:
        return EFFORT_POINTS[self.disposition]

    @classmethod
    def from_pattern(cls, p: Pattern, category: str, **kw) -> Finding:
        return cls(
            category=category,
            pattern=p.key,
            legacy=p.legacy,
            disposition=p.disposition,
            target=p.target,
            guidance=p.guidance,
            **kw,
        )

    def to_dict(self) -> dict:
        return {**asdict(self), "points": self.points}


def infopath_finding(key: str, category: str, **kw) -> Finding:
    return Finding.from_pattern(INFOPATH[key], category, **kw)


def spd_finding(key: str, **kw) -> Finding:
    return Finding.from_pattern(SPD.get(key, SPD["unknown"]), "workflow action", **kw)


@dataclass
class FieldInfo:
    name: str
    xsd_type: str
    required: bool
    repeating: bool
    group: str = ""


@dataclass
class Report:
    kind: str  # "InfoPath form" | "SharePoint Designer 2010 workflow" | ...
    name: str
    source: str
    findings: list[Finding] = field(default_factory=list)
    fields: list[FieldInfo] = field(default_factory=list)
    views: list[str] = field(default_factory=list)
    connections: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def points(self) -> int:
        return sum(f.points for f in self.findings)

    def count(self, disposition: str) -> int:
        return sum(1 for f in self.findings if f.disposition == disposition)

    @property
    def tier(self) -> str:
        # Thresholds are a starting point for wave planning; calibrate them against delivered forms.
        if self.points < 20:
            return "Simple"
        if self.points < 45:
            return "Medium"
        return "Complex"

    @property
    def wave(self) -> int:
        if self.count("escalate"):
            return 3
        return {"Simple": 1, "Medium": 2, "Complex": 3}[self.tier]

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "name": self.name,
            "source": self.source,
            "summary": {
                "points": self.points,
                "tier": self.tier,
                "wave": self.wave,
                **{d: self.count(d) for d in ("convert", "remediate", "redesign", "escalate")},
            },
            "fields": [asdict(f) for f in self.fields],
            "views": self.views,
            "connections": self.connections,
            "warnings": self.warnings,
            "findings": [f.to_dict() for f in self.findings],
        }
