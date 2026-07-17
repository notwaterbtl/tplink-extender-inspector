# Changelog

## 0.2.0

- GitHub-ready repository structure.
- Added GitHub Actions CI and build workflow.
- Added YAML issue templates and PR template.
- Added development, usage, safety, and model-support documentation.
- Added `requirements-dev.txt`, `MANIFEST.in`, `Makefile`, and `.editorconfig`.
- Fixed output tee restoration so stdout/stderr are restored before closing saved-output files.
- Added `--version` CLI flag.
- Changed GUI default IP field to blank for public release.
- Improved `.gitignore` so router captures/logs are ignored while example JSON stays trackable.

## 0.1.2

- Added GUI/CLI hex-byte annotations for known region fields.
- Added `--no-decode-hex`.

## 0.1.1

- Improved dependency notes and GUI startup errors.
- Added environment doctor.

## 0.1.0

- Initial CLI and GUI package.
- Read-only support for tested RE315/RE300 UI family.
