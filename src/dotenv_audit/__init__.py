"""dotenv-audit: validate .env files against .env.example schemas."""

from .parser import Diagnostic, EnvEntry, ParseResult, parse_env_file, parse_env_text
from .validator import AuditReport, Finding, FindingKind, audit_env_files, audit_env_text

__all__ = [
    "AuditReport",
    "Diagnostic",
    "EnvEntry",
    "Finding",
    "FindingKind",
    "ParseResult",
    "audit_env_files",
    "audit_env_text",
    "parse_env_file",
    "parse_env_text",
]

__version__ = "0.1.0"
