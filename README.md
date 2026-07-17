# TP-Link Extender Inspector

[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A read-only local inspector for TP-Link RE-series range extenders using the newer encrypted local web UI.

It includes both a command-line interface and a small Tkinter desktop GUI.

> **Use this only on devices you own or are authorized to administer.** This project is not a password-guessing tool, scanner, exploit framework, firmware flasher, or remote-management bypass.

## Supported / tested devices

Currently tested against devices in the same TP-Link web UI family as:

| Model | Hardware | Firmware family | Status |
|---|---:|---|---|
| RE315 | v1 | 1.1.x | Working |
| RE300 | v2 | 1.1.x | Working |

Other TP-Link RE-series extenders may work if they use the same encrypted MER/GDPR web UI flow. Please open a GitHub issue with **redacted** output if you test another model.

## Features

- Encrypted local web UI login compatible with tested RE300/RE315 firmware.
- Read-only status, clients, Wi-Fi, LAN, DHCP, firmware, LED, cloud, logs, usage, and schedule views.
- Multi-extender support from the CLI and GUI.
- Tkinter GUI with redaction defaults and a built-in environment doctor.
- JSON output for automation.
- Watch mode for summaries or connected clients.
- Safe firmware version check. It triggers the web UI's online version-check flow but does **not** install firmware.
- Known hex-byte annotations such as `countryCode: 0x4b55 -> UK`.
- Public-IP safety guard by default.
- Wi-Fi secrets, tokens, AES keys, hashes, IDs, and PIN-like fields redacted by default.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 tplink.py --doctor
```

Run a summary:

```bash
python3 tplink.py --ip 192.168.1.121 --summary
```

Run the GUI:

```bash
python3 tplink_gui.py
```

## Dependencies

Python package dependencies are in `requirements.txt`:

```text
requests
pycryptodome
```

The GUI also needs **Tkinter**. Tkinter is part of Python, but on many Linux distributions it is shipped as an OS package rather than a pip package.

Check Tkinter:

```bash
python3 -m tkinter
```

Install it if needed:

```bash
# Debian / Ubuntu / Raspberry Pi OS
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter

# Arch
sudo pacman -S tk

# openSUSE
sudo zypper install python3-tk
```

## CLI usage

Run from the project folder:

```bash
python3 tplink.py --ip 192.168.1.121 --summary
```

After editable install:

```bash
python3 -m pip install -e .
tplink-inspector --ip 192.168.1.121 --summary
```

Common commands:

```bash
# Concise status summary
python3 tplink.py --ip 192.168.1.121 --summary

# Connected clients
python3 tplink.py --ip 192.168.1.121 --devices

# Multiple extenders
python3 tplink.py --ip 192.168.1.121 --ip 192.168.1.80 --summary

# Full known read-only dump, redacted by default
python3 tplink.py --ip 192.168.1.121 --all --save-output tplink-all.log

# JSON output
python3 tplink.py --ip 192.168.1.121 --summary --format json

# Watch connected clients every 10 seconds
python3 tplink.py --ip 192.168.1.121 --devices --watch 10

# Show known API map
python3 tplink.py --list-menu-map

# Safe firmware version check. Does not install firmware.
python3 tplink.py --ip 192.168.1.121 --check-upgrade
```

Advanced/raw read-only probing:

```bash
python3 tplink.py --ip 192.168.1.121 --read-name clients
python3 tplink.py --ip 192.168.1.121 --read '13|1,0,0'
python3 tplink.py --ip 192.168.1.121 --op 'wlan channel 5g'
```

## GUI usage

```bash
python3 tplink_gui.py
```

The GUI supports comma-separated extender IPs, for example:

```text
192.168.1.121, 192.168.1.80
```

Available actions include Summary, Devices, Wi-Fi, Network, Firmware, Check Upgrade, LED, and Dump All.

If the GUI does not start, run:

```bash
python3 tplink_doctor.py
```

## Output redaction

Redaction is enabled by default. The tool redacts:

- session tokens
- obfuscated login key (`lgkey`)
- AES session key/IV
- password hash
- Wi-Fi passwords
- WPS/PIN-like fields
- device, hardware, firmware, and OEM identifiers

Use `--show-secrets` only for private debugging. Do not paste unredacted output into public GitHub issues.

## Safety model

The default operating model is local, read-only inspection.

This project intentionally does **not** include:

- password brute forcing
- credential spraying
- internet-wide scanning
- firmware flashing
- factory reset
- reboot commands
- setting writes
- bypassing authentication

The client refuses public IP targets by default. Use `--allow-public-target` only when you explicitly own or are authorized to test that target.

## Known API map

The most useful mapped read blocks are:

| Name | Payload | Meaning |
|---|---:|---|
| `device-info` | `0|1,0,0` | model, firmware, hardware identifiers |
| `lan` | `4|1,0,0#1|1,0,0` | LAN IP, gateway, DNS, device MAC |
| `clients` | `13|1,0,0` | connected station/client table |
| `wireless-all` | `32|1,0,0#32|2,0,0#33|1,1,0#33|2,1,0` | wireless/root/extender state |
| `firmware` | `0|1,0,0#65|1,0,0#66|1,0,0#120|1,0,0` | firmware and auto-update state |
| `led` | `112|1,0,0#113|1,0,0` | LED and night mode |
| `high-speed` | `122|1,0,0` | high-speed mode/link state |
| `cloud` | `68|1,0,0` | TP-Link cloud binding state |

Run `python3 tplink.py --list-menu-map` for the full list.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
python3 -m pytest
python3 -m compileall -q .
```

Build a local package:

```bash
python3 -m pip install build
python3 -m build
```

## Repository layout

```text
tplink.py                      # CLI launcher
tplink_gui.py                  # GUI launcher
tplink_doctor.py               # environment doctor launcher
tplink_inspector/
  client.py                    # authenticated encrypted TP-Link web UI client
  crypto.py                    # TP-Link obfuscation, RSA, AES-CBC helpers
  parsing.py                   # MER/plain response parsing and redaction
  maps.py                      # known menu/read/op mappings
  reports.py                   # text/JSON report rendering
  cli.py                       # argparse CLI
  gui.py                       # Tkinter GUI
  doctor.py                    # dependency/Tkinter diagnostics
docs/                          # user and maintainer docs
tests/                         # pytest tests
.github/                       # CI, issue templates, PR template
```

## Important trademark note

This project is not affiliated with, endorsed by, sponsored by, or supported by TP-Link. TP-Link product names are used only to identify compatible devices.

## License

MIT. See [LICENSE](LICENSE).
