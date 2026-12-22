"""Schema validation comparing a .env file against a .env.example template."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from .parser import ParseResult, parse_env_file, parse_env_text


class FindingKind(str, Enum):
    """Categories of validation findings."""

    MISSING_KEY = "missing_key"
    EXTRA_KEY = "extra_key"
    EMPTY_VALUE = "empty_value"
    DUPLICATE_KEY = "duplicate_key"
    SYNTAX_ERROR = "syntax_error"


@dataclass(frozen=True)
class Finding:
    """A single validation finding reported by dotenv-audit."""

    kind: FindingKind
    key: str | None
    message: str
    line_number: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "key": self.key,
            "message": self.message,
            "line_number": self.line_number,
        }


@dataclass
class AuditReport:
    """Complete result of auditing a .env file against a template."""

    env_path: str
    example_path: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.findings

    def has_errors(self, *, strict: bool = False) -> bool:
        if strict:
            return bool(self.findings)
        return any(f.kind is not FindingKind.EXTRA_KEY for f in self.findings)

    def to_dict(self) -> dict[str, Any]:
        return {
            "env_path": self.env_path,
            "example_path": self.example_path,
            "ok": self.ok,
            "findings": [f.to_dict() for f in self.findings],
        }


def _compare_results(
    env_result: ParseResult,
    example_result: ParseResult,
    *,
    env_path: str,
    example_path: str,
    allow_empty: bool = False,
) -> AuditReport:
    findings: list[Finding] = []

    for diag in example_result.diagnostics:
        findings.append(
            Finding(
                kind=FindingKind.SYNTAX_ERROR,
                key=None,
                message=f"Template ({example_path}): {diag.message}",
                line_number=diag.line_number,
            )
        )

    for diag in env_result.diagnostics:
        findings.append(
            Finding(
                kind=FindingKind.SYNTAX_ERROR,
                key=None,
                message=diag.message,
                line_number=diag.line_number,
            )
        )

    for dup in env_result.duplicates:
        findings.append(
            Finding(
                kind=FindingKind.DUPLICATE_KEY,
                key=dup.key,
                message=f"Duplicate key '{dup.key}' defined again",
                line_number=dup.line_number,
            )
        )

    for key in example_result.entries:
        if key not in env_result.entries:
            findings.append(
                Finding(
                    kind=FindingKind.MISSING_KEY,
                    key=key,
                    message=f"Missing required key '{key}' from {example_path}",
                )
            )
        elif not allow_empty and env_result.entries[key].value == "":
            entry = env_result.entries[key]
            findings.append(
                Finding(
                    kind=FindingKind.EMPTY_VALUE,
                    key=key,
                    message=f"Key '{key}' is defined with an empty value",
                    line_number=entry.line_number,
                )
            )

    for key, entry in env_result.entries.items():
        if key not in example_result.entries:
            findings.append(
                Finding(
                    kind=FindingKind.EXTRA_KEY,
                    key=key,
                    message=f"Undocumented extra key '{key}' not present in {example_path}",
                    line_number=entry.line_number,
                )
            )

    return AuditReport(
        env_path=env_path,
        example_path=example_path,
        findings=findings,
    )


def audit_env_text(
    env_text: str,
    example_text: str,
    *,
    env_path: str = ".env",
    example_path: str = ".env.example",
    allow_empty: bool = False,
) -> AuditReport:
    """Audit dotenv text directly against a template string."""
    env_result = parse_env_text(env_text)
    example_result = parse_env_text(example_text)
    return _compare_results(
        env_result,
        example_result,
        env_path=env_path,
        example_path=example_path,
        allow_empty=allow_empty,
    )


def audit_env_files(
    env_path: str | Path,
    example_path: str | Path,
    *,
    allow_empty: bool = False,
) -> AuditReport:
    """Audit a .env file on disk against a .env.example template."""
    env_result = parse_env_file(env_path)
    example_result = parse_env_file(example_path)
    return _compare_results(
        env_result,
        example_result,
        env_path=str(env_path),
        example_path=str(example_path),
        allow_empty=allow_empty,
    )
