# Security Policy

TP-Link Extender Inspector is for read-only inspection of TP-Link extenders that you own or are authorized to administer.

## Supported versions

This is an alpha project. Security-relevant fixes will be applied to the latest released version.

## Safety defaults

- Refuses public IP targets unless `--allow-public-target` is supplied.
- Redacts session tokens, AES keys, hashes, Wi-Fi passwords, WPS/PIN-like fields, and device identifiers by default.
- Does not implement password brute forcing, credential spraying, internet scanning, firmware flashing, rebooting, reset, or settings-write actions.
- Firmware check only asks the device to perform the same online version check as the web UI; it does not install firmware.

## Reporting security-sensitive issues

Please do not open public issues containing exploit instructions, secrets, passwords, raw HARs, session tokens, device IDs, or unredacted logs.

For normal bugs, open a GitHub issue using redacted output only. For a security-sensitive concern, describe the issue at a high level first and avoid posting operational abuse details publicly.

## Out of scope

Requests or contributions for unauthorized access, brute force, credential stuffing, internet-wide scanning, stealth, persistence, or bypassing authentication are out of scope and will be declined.
