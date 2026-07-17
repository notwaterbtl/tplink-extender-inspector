# Model Support

## Tested devices

| Model | Hardware | Firmware family | Login | Summary | Clients | Wi-Fi | Firmware check |
|---|---:|---|---|---|---|---|---|
| RE315 | v1 | 1.1.x | Yes | Yes | Yes | Yes | Yes |
| RE300 | v2 | 1.1.x | Yes | Yes | Yes | Yes | Yes |

## Adding a new model

1. Run the doctor.
2. Run a redacted summary.
3. Run a redacted full dump.
4. Confirm no secrets are present before sharing.
5. Open a GitHub issue with model, hardware version, firmware version, and what worked.

Recommended commands:

```bash
python3 tplink.py --ip YOUR_DEVICE_IP --summary --save-output summary.log
python3 tplink.py --ip YOUR_DEVICE_IP --all --save-output all.log
```

Do not upload HAR files or unredacted logs to public issues.
