# Usage Guide

## Start with the doctor

```bash
python3 tplink_doctor.py
```

The doctor checks Python, `requests`, `pycryptodome`, Tkinter, and display environment variables.

## CLI summary

```bash
python3 tplink.py --ip 192.168.1.121 --summary
```

The script prompts for the local web-panel password. Prompting is safer than passing a password on the command line because shell history and process listings can expose command-line arguments.

## Multi-extender summary

```bash
python3 tplink.py --ip 192.168.1.121 --ip 192.168.1.80 --summary
```

The same password is used for all targets in one run. Run separate commands if devices use different passwords.

## Save output

```bash
python3 tplink.py --ip 192.168.1.121 --summary --save-output summary.log
```

Saved output is redacted by default. Still review logs before sharing them.

## JSON output

```bash
python3 tplink.py --ip 192.168.1.121 --summary --format json
```

JSON output keeps raw field values and applies secret redaction unless `--show-secrets` is used.

## GUI

```bash
python3 tplink_gui.py
```

Enter one IP or multiple comma-separated IPs, enter the local web-panel password, then choose an action.

## Raw read-only requests

These are useful when adding support for a new model:

```bash
python3 tplink.py --list-menu-map
python3 tplink.py --ip 192.168.1.121 --read-name clients
python3 tplink.py --ip 192.168.1.121 --read '13|1,0,0'
python3 tplink.py --ip 192.168.1.121 --op 'wlan channel 5g'
```

Keep raw probing read-only and do not add write/reset/reboot/brute-force features.
