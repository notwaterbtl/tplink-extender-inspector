## Summary

Describe the change and why it is useful.

## Safety checklist

- [ ] This keeps default behavior read-only.
- [ ] This does not add brute-force, credential spraying, scanning, reset, reboot, or firmware flashing.
- [ ] This keeps secrets redacted by default.
- [ ] I did not commit HAR files, logs, passwords, tokens, or device IDs.

## Testing

```bash
python3 -m compileall -q .
python3 -m pytest
```

Paste relevant redacted output if needed.
