import csv
import json

from legacy_analyzer import portfolio
from legacy_analyzer.catalog import DISPOSITIONS, INFOPATH, SPD
from legacy_analyzer.cli import main
from scripts.gen_docs import DOC, render


def test_catalog_is_consistent():
    for p in [*INFOPATH.values(), *SPD.values()]:
        assert p.disposition in DISPOSITIONS, p.key
    assert all(k == p.key for k, p in {**INFOPATH, **SPD}.items())


def test_generated_docs_are_up_to_date():
    assert DOC.read_text(encoding="utf-8") == render(), "run: python scripts/gen_docs.py"


def test_portfolio_plans_waves(samples):
    reports, errors = portfolio.scan(samples)
    assert not errors
    # 3 packaged forms + 3 extracted folders + 2 workflows
    assert len(reports) == 8
    rows = list(csv.DictReader(portfolio.to_csv(reports).splitlines()))
    assert [int(r["wave"]) for r in rows] == sorted(int(r["wave"]) for r in rows)
    assert {r["name"] for r in rows if r["wave"] == "1"} == {"LeaveRequest"}


def test_cli_analyze_json(samples, capsys):
    assert main(["analyze", str(samples / "forms" / "leave-request.xsn"), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["tier"] == "Simple"
    assert all("points" in f for f in data["findings"])


def test_cli_portfolio_writes_outputs(samples, tmp_path):
    assert main(["portfolio", str(samples / "forms"), "-o", str(tmp_path)]) == 0
    assert {p.name for p in tmp_path.iterdir()} >= {"portfolio.csv", "portfolio.md", "travel-request.md"}
    assert "Decisions needed before build" in (tmp_path / "travel-request.md").read_text()


def test_cli_reports_bad_input(tmp_path, capsys):
    bad = tmp_path / "x.xsn"
    bad.write_bytes(b"nope")
    assert main(["analyze", str(bad)]) == 2
    assert "not a CAB archive" in capsys.readouterr().err
