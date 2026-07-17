# Safety and Scope

TP-Link Extender Inspector is a local, read-only administration aid for devices you own or are authorized to manage.

## What it does

- Authenticates to the local web UI with the same login flow as the browser UI.
- Reads mapped status/menu blocks.
- Formats summaries and redacted logs.
- Checks firmware version availability without installing firmware.

## What it does not do

- No brute force.
- No credential spraying.
- No scanning the internet.
- No reboot/reset commands.
- No settings writes.
- No firmware upload/install.
- No authentication bypass.

## Public-IP safety guard

By default the client refuses public IP targets. This is intentional. The tool is for LAN administration. `--allow-public-target` exists only for explicitly authorized testing.

## Sensitive output

Even redacted output can reveal network topology, model information, firmware versions, and LAN IP addresses. Treat logs as sensitive unless you have reviewed them.
