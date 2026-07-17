"""Environment diagnostics for TP-Link Extender Inspector."""
from __future__ import annotations

import importlib
import os
import platform
import sys
from importlib import metadata


def _version(package: str) -> str:
    try:
        return metadata.version(package)
    except Exception:
        return "unknown"


def _check_import(module: str) -> tuple[bool, str]:
    try:
        importlib.import_module(module)
        return True, "OK"
    except Exception as exc:
        return False, f"FAIL: {exc}"


def collect_diagnostics() -> str:
    lines: list[str] = []
    lines.append("TP-Link Extender Inspector doctor")
    lines.append("-" * 80)
    lines.append(f"Python:      {sys.version.split()[0]} ({sys.executable})")
    lines.append(f"Platform:    {platform.platform()}")
    lines.append(f"CWD:         {os.getcwd()}")
    lines.append(f"DISPLAY:     {os.environ.get('DISPLAY', '') or '(not set)'}")
    lines.append(f"WAYLAND:     {os.environ.get('WAYLAND_DISPLAY', '') or '(not set)'}")
    lines.append("")

    checks = [
        ("requests", "requests", "requests"),
        ("Crypto.Cipher.AES", "Crypto", "pycryptodome"),
        ("Crypto.PublicKey.RSA", "Crypto", "pycryptodome"),
        ("tkinter", "tkinter", "system Tk/Tkinter"),
    ]
    for module, import_name, package in checks:
        ok, detail = _check_import(module)
        status = "OK" if ok else "FAIL"
        version = _version(package) if package not in {"system Tk/Tkinter"} else "stdlib/OS package"
        lines.append(f"{module:<24} {status:<5} {version:<18} {detail}")

    lines.append("")
    lines.append("If requests/Crypto failed:")
    lines.append("  python3 -m venv .venv")
    lines.append("  source .venv/bin/activate")
    lines.append("  python3 -m pip install -r requirements.txt")
    lines.append("")
    lines.append("If tkinter failed:")
    lines.append("  Debian/Ubuntu/Raspberry Pi OS: sudo apt install python3-tk")
    lines.append("  Fedora:                    sudo dnf install python3-tkinter")
    lines.append("  Arch:                      sudo pacman -S tk")
    lines.append("  openSUSE:                  sudo zypper install python3-tk")
    lines.append("")
    lines.append("To verify Tk directly:")
    lines.append("  python3 -m tkinter")
    return "\n".join(lines)


def main() -> int:
    print(collect_diagnostics())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
