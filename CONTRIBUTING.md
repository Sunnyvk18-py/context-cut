# Contributing to ContextCut

Thanks for your interest in contributing!

## Development setup

```bash
pip install -e ".[dev,dashboard]"
pytest tests/
python examples/no_api_key_example.py
```

## Code style

- Python: Black + Ruff (line length 100)
- TypeScript: strict mode via `tsc --noEmit`

## Pull requests

1. Fork and create a feature branch
2. Add tests for new behavior
3. Ensure CI passes (`ruff`, `black`, `pytest`, no-api-key example)
4. Open a PR with a clear description

## Reporting issues

Include: Python version, model used, minimal repro script, and the ContextCut report if available.
