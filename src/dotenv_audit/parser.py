"""Parser for .env and .env.example files with line-level diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re

_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")


@dataclass(frozen=True)
class EnvEntry:
    """A single key/value assignment parsed from a dotenv file."""

    key: str
    value: str
    line_number: int


@dataclass(frozen=True)
class Diagnostic:
    """A syntax or structural issue discovered while parsing."""

    kind: str
    message: str
    line_number: int


@dataclass
class ParseResult:
    """Parsed entries and diagnostics for a dotenv file."""

    entries: dict[str, EnvEntry] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    duplicates: list[EnvEntry] = field(default_factory=list)


def _strip_inline_comment(value: str) -> str:
    """Strip an unquoted trailing comment starting with whitespace + '#'."""
    for idx, ch in enumerate(value):
        if ch == "#" and idx > 0 and value[idx - 1].isspace():
            return value[:idx].rstrip()
    return value.rstrip()


def _parse_value(raw_value: str) -> tuple[str, str | None]:
    """Parse a raw right-hand side value.

    Returns ``(parsed_value, error_message)``.
    """
    value = raw_value.strip()
    if not value:
        return "", None

    if value[0] in ('"', "'"):
        quote = value[0]
        escaped = False
        chars: list[str] = []
        end_idx: int | None = None
        for idx in range(1, len(value)):
            ch = value[idx]
            if quote == '"' and ch == "\\" and not escaped:
                escaped = True
                continue
            if escaped:
                escape_map = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
                chars.append(escape_map.get(ch, "\\" + ch))
                escaped = False
                continue
            if ch == quote:
                end_idx = idx
                break
            chars.append(ch)

        if end_idx is None:
            return "", f"Unterminated {quote} quoted value"

        trailing = value[end_idx + 1 :].strip()
        if trailing and not trailing.startswith("#"):
            return "", f"Unexpected trailing characters after closing {quote}"

        return "".join(chars), None

    return _strip_inline_comment(value), None


def parse_env_text(text: str) -> ParseResult:
    """Parse dotenv file content into entries and diagnostics."""
    result = ParseResult()

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if stripped.startswith("export ") or stripped.startswith("export\t"):
            stripped = stripped[len("export") :].lstrip()

        if "=" not in stripped:
            result.diagnostics.append(
                Diagnostic(
                    kind="malformed_line",
                    message=f"Expected KEY=VALUE assignment, got: {stripped}",
                    line_number=line_number,
                )
            )
            continue

        raw_key, raw_value = stripped.split("=", 1)
        key = raw_key.strip()
        if not key or not _KEY_PATTERN.match(key):
            result.diagnostics.append(
                Diagnostic(
                    kind="invalid_key",
                    message=f"Invalid variable name: {key!r}",
                    line_number=line_number,
                )
            )
            continue

        value, error = _parse_value(raw_value)
        if error is not None:
            result.diagnostics.append(
                Diagnostic(
                    kind="invalid_value",
                    message=f"{key}: {error}",
                    line_number=line_number,
                )
            )
            continue

        entry = EnvEntry(key=key, value=value, line_number=line_number)
        if key in result.entries:
            result.duplicates.append(entry)
        result.entries[key] = entry

    return result


def parse_env_file(path: str | Path) -> ParseResult:
    """Read and parse a dotenv file from disk using UTF-8."""
    content = Path(path).read_text(encoding="utf-8")
    return parse_env_text(content)
