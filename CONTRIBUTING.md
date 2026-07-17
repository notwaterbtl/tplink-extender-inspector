# Contributing

Thanks for helping improve TP-Link Extender Inspector.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
python3 -m pytest
```

## Adding a new model

1. Run a redacted summary:

   ```bash
   python3 tplink.py --ip YOUR_DEVICE_IP --summary --save-output summary.log
   ```

2. Run a redacted full dump:

   ```bash
   python3 tplink.py --ip YOUR_DEVICE_IP --all --save-output all.log
   ```

3. Review the output manually before sharing.
4. Include model, hardware version, firmware version, and which commands worked.

## Contribution rules

- Do not contribute brute-force, scanning, or unauthorized-access features.
- Keep default behavior read-only.
- Keep redaction enabled by default.
- Do not commit HAR files, passwords, tokens, logs, WPS PINs, Wi-Fi secrets, or device IDs.
- Add tests for parser, redaction, or formatting changes.
