#!/usr/bin/env bash
set -euo pipefail

python3 -m compileall -q .
python3 -m pytest -q
python3 tplink.py --version
python3 tplink.py --list-menu-map >/dev/null
python3 tplink.py --doctor

echo "Release checks passed."
