# dotenv-audit

Validate `.env` files against a `.env.example` template with zero runtime dependencies.

## Features

- Detects **missing required keys** declared in `.env.example`.
- Detects **empty values** for required keys (configurable via `--allow-empty`).
- Detects **duplicate keys** inside `.env`.
- Reports **undocumented extra keys** (warning by default, error with `--strict`).
- Reports **syntax errors** such as malformed lines, invalid variable names, or unterminated quotes.
- Supports `export KEY=VALUE`, single/double quotes, escape sequences, and inline `#` comments.
- Machine-readable `--json` output for CI pipelines.

## Installation

```bash
pip install -e .
```

For development and running tests:

```bash
pip install -e ".[dev]"
```

## Usage

### CLI

```bash
dotenv-audit check .env --example .env.example
```

Flags:

- `--example PATH`: Path to the template file (default: `.env.example`).
- `--strict`: Exit `1` if undocumented extra keys are present.
- `--allow-empty`: Allow keys defined in the template to have empty values.
- `--json`: Print structured JSON output.

Exit codes:

- `0`: Validation passed (no blocking findings).
- `1`: Validation failed (one or more blocking findings).
- `2`: Usage or file I/O error.

### Python API

```python
from dotenv_audit import audit_env_files, audit_env_text

report = audit_env_files(".env", ".env.example")
if not report.ok:
    for finding in report.findings:
        print(finding.kind.value, finding.message)
```

## Development

```bash
pytest -v
```

## License

MIT — see [LICENSE](LICENSE).
