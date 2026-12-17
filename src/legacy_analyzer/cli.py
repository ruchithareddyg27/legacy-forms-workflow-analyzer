"""Command line: `legacy-analyzer analyze <file>` and `legacy-analyzer portfolio <folder>`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, portfolio
from .report import to_json, to_markdown


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="legacy-analyzer", description="Plan InfoPath and SharePoint Designer migrations to the Power Platform."
    )
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyze", help="Analyze one .xsn, extracted form folder, .xoml or .xaml")
    a.add_argument("path", type=Path)
    a.add_argument("--format", choices=["md", "json"], default="md")
    a.add_argument("-o", "--out", type=Path, help="Write to a file instead of stdout")

    p = sub.add_parser("portfolio", help="Analyze every form and workflow under a folder")
    p.add_argument("folder", type=Path)
    p.add_argument(
        "-o",
        "--out-dir",
        type=Path,
        required=True,
        help="Writes portfolio.csv, portfolio.md and one report per item here",
    )

    args = ap.parse_args(argv)
    try:
        if args.cmd == "analyze":
            report = portfolio.analyze_path(args.path)
            text = to_json(report) if args.format == "json" else to_markdown(report)
            if args.out:
                args.out.write_text(text, encoding="utf-8")
            else:
                sys.stdout.write(text)
            return 0

        reports, errors = portfolio.scan(args.folder)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "portfolio.csv").write_text(portfolio.to_csv(reports), encoding="utf-8")
        (args.out_dir / "portfolio.md").write_text(portfolio.to_markdown(reports, errors), encoding="utf-8")
        for r in reports:
            stem = Path(r.source).stem
            (args.out_dir / f"{stem}.md").write_text(to_markdown(r), encoding="utf-8")
            (args.out_dir / f"{stem}.json").write_text(to_json(r), encoding="utf-8")
        print(f"{len(reports)} analyzed, {len(errors)} failed -> {args.out_dir}")
        return 1 if errors else 0
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
