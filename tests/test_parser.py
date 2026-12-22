"""Unit tests for dotenv_audit.parser."""

from dotenv_audit.parser import parse_env_text


def test_parses_basic_comments_and_export() -> None:
    text = """
    # Leading comment
    APP_ENV=production
    export API_KEY=secret-value # inline comment
    HASH_IN_VALUE=abc#def
    """
    result = parse_env_text(text)

    assert result.diagnostics == []
    assert result.duplicates == []
    assert result.entries["APP_ENV"].value == "production"
    assert result.entries["API_KEY"].value == "secret-value"
    assert result.entries["HASH_IN_VALUE"].value == "abc#def"


def test_parses_quoted_values_and_escapes() -> None:
    text = (
        'DOUBLE="hello\\nworld # keep"\n'
        "SINGLE='literal\\nvalue'\n"
        'EMPTY_QUOTED=""\n'
    )
    result = parse_env_text(text)

    assert result.diagnostics == []
    assert result.entries["DOUBLE"].value == "hello\nworld # keep"
    assert result.entries["SINGLE"].value == "literal\\nvalue"
    assert result.entries["EMPTY_QUOTED"].value == ""


def test_reports_duplicate_keys_and_keeps_last_value() -> None:
    text = "PORT=8000\nPORT=9000\n"
    result = parse_env_text(text)

    assert result.diagnostics == []
    assert len(result.duplicates) == 1
    assert result.duplicates[0].key == "PORT"
    assert result.duplicates[0].line_number == 2
    assert result.entries["PORT"].value == "9000"


def test_reports_malformed_lines_invalid_keys_and_unterminated_quotes() -> None:
    text = (
        "NOT_AN_ASSIGNMENT\n"
        "1BAD_KEY=value\n"
        'UNTERMINATED="oops\n'
        'TRAILING="ok" extra\n'
    )
    result = parse_env_text(text)

    assert result.entries == {}
    kinds = [d.kind for d in result.diagnostics]
    assert kinds == [
        "malformed_line",
        "invalid_key",
        "invalid_value",
        "invalid_value",
    ]
