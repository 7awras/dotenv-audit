"""Unit tests for dotenv_audit.validator."""

from dotenv_audit.validator import FindingKind, audit_env_text


def test_matching_env_is_ok() -> None:
    report = audit_env_text(
        env_text="HOST=localhost\nPORT=5432\n",
        example_text="HOST=\nPORT=\n",
    )

    assert report.ok is True
    assert report.has_errors() is False
    assert report.has_errors(strict=True) is False


def test_detects_missing_extra_empty_and_duplicate_keys() -> None:
    report = audit_env_text(
        env_text="HOST=\nEXTRA=1\nHOST=localhost\nEXTRA=2\n",
        example_text="HOST=\nSECRET=\n",
    )

    kinds = {f.kind for f in report.findings}
    assert FindingKind.MISSING_KEY in kinds
    assert FindingKind.EXTRA_KEY in kinds
    assert FindingKind.DUPLICATE_KEY in kinds
    assert report.has_errors() is True


def test_empty_value_controlled_by_allow_empty() -> None:
    strict_report = audit_env_text(
        env_text="TOKEN=\n",
        example_text="TOKEN=\n",
        allow_empty=False,
    )
    assert any(f.kind is FindingKind.EMPTY_VALUE for f in strict_report.findings)
    assert strict_report.has_errors() is True

    permissive_report = audit_env_text(
        env_text="TOKEN=\n",
        example_text="TOKEN=\n",
        allow_empty=True,
    )
    assert permissive_report.ok is True


def test_extra_key_fails_only_in_strict_mode() -> None:
    report = audit_env_text(
        env_text="HOST=localhost\nDEBUG=true\n",
        example_text="HOST=\n",
    )

    assert report.ok is False
    assert report.has_errors(strict=False) is False
    assert report.has_errors(strict=True) is True


def test_syntax_errors_in_env_and_template_are_reported() -> None:
    report = audit_env_text(
        env_text="BROKEN\n",
        example_text="BAD TEMPLATE LINE\n",
    )

    syntax_findings = [
        f for f in report.findings if f.kind is FindingKind.SYNTAX_ERROR
    ]
    assert len(syntax_findings) == 2
    assert report.has_errors() is True
