"""Command-line interface for dotenv-audit."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from .validator import AuditReport, audit_env_files


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dotenv-audit",
        description="Validate .env files against a .env.example template.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser(
        "check",
        help="Compare a .env file against a .env.example template.",
    )
    check.add_argument("env_file", help="Path to the .env file to validate.")
    check.add_argument(
        "--example",
        default=".env.example",
        help="Path to the template file (default: .env.example).",
    )
    check.add_argument(
        "--strict",
        action="store_true",
        help="Treat undocumented extra keys as errors (non-zero exit code).",
    )
    check.add_argument(
        "--allow-empty",
        action="store_true",
        help="Allow keys present in the template to have empty values.",
    )
    check.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit validation results as JSON.",
    )
    return parser


def _format_report(report: AuditReport) -> str:
    if report.ok:
        return f"OK: {report.env_path} matches {report.example_path}"

    lines: list[str] = []
    for finding in report.findings:
        location = f"line {finding.line_number}" if finding.line_number else "global"
        lines.append(f"[{finding.kind.value}] ({location}) {finding.message}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point returning process exit code (0=ok, 1=findings, 2=usage/IO error)."""
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    if args.command == "check":
        try:
            report = audit_env_files(
                args.env_file,
                args.example,
                allow_empty=args.allow_empty,
            )
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        if args.as_json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(_format_report(report))

        return 1 if report.has_errors(strict=args.strict) else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
