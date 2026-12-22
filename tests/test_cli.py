"""CLI tests for dotenv_audit.cli."""

import json
from pathlib import Path

from dotenv_audit.cli import main


def test_cli_check_passes_for_valid_env(tmp_path: Path, capsys) -> None:
    env_file = tmp_path / ".env"
    example_file = tmp_path / ".env.example"
    env_file.write_text("DATABASE_URL=postgres://localhost/db\n", encoding="utf-8")
    example_file.write_text("DATABASE_URL=\n", encoding="utf-8")

    code = main(["check", str(env_file), "--example", str(example_file)])
    out = capsys.readouterr().out

    assert code == 0
    assert out.startswith("OK:")


def test_cli_check_json_and_strict_exit_code(tmp_path: Path, capsys) -> None:
    env_file = tmp_path / ".env"
    example_file = tmp_path / ".env.example"
    env_file.write_text("HOST=localhost\nEXTRA=1\n", encoding="utf-8")
    example_file.write_text("HOST=\n", encoding="utf-8")

    code_default = main(
        ["check", str(env_file), "--example", str(example_file), "--json"]
    )
    payload = json.loads(capsys.readouterr().out)
    assert code_default == 0
    assert payload["ok"] is False
    assert payload["findings"][0]["kind"] == "extra_key"

    code_strict = main(
        ["check", str(env_file), "--example", str(example_file), "--strict"]
    )
    assert code_strict == 1


def test_cli_missing_file_returns_2(tmp_path: Path, capsys) -> None:
    missing = tmp_path / "does-not-exist.env"
    example = tmp_path / ".env.example"
    example.write_text("A=\n", encoding="utf-8")

    code = main(["check", str(missing), "--example", str(example)])
    err = capsys.readouterr().err

    assert code == 2
    assert "error:" in err
