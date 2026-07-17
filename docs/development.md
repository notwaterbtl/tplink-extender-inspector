# Development Guide

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements-dev.txt
```

## Checks

```bash
python3 -m compileall -q .
python3 -m pytest
```

## Build

```bash
python3 -m build
```

## Release checklist

1. Bump `tplink_inspector/__init__.py` and `pyproject.toml` versions.
2. Run tests and compile check.
3. Confirm `.gitignore` catches logs, HARs, and secrets.
4. Confirm README examples still work.
5. Run `python3 tplink.py --doctor`.
6. Build with `python3 -m build`.
7. Tag the release.
8. Upload source ZIP/wheel if desired.

## Coding rules

- Keep default behavior read-only.
- Keep redaction enabled by default.
- Avoid model-specific assumptions unless guarded by fields or tests.
- Add tests for parsing, redaction, and display formatting changes.
- Do not commit real logs, HARs, tokens, passwords, or firmware dumps.
