"""Response parsing, device filtering, and redaction helpers."""
from __future__ import annotations

from copy import deepcopy
from typing import Any
from urllib.parse import unquote

SECRET_KEYS = {
    "password",
    "passwd",
    "pwd",
    "cpasswd",
    "cpsksecret",
    "cradiussecret",
    "cuspin",
    "cusrpin",
    "token",
    "lgkey",
    "encryptoraes",
    "encryptorhash",
    "deviceid",
    "hardwareid",
    "firmwareid",
    "oem_id",
    "uuid",
}


# Router fields where TP-Link stores short byte-coded identifiers as hex.
# These are intentionally exact keys so product/firmware IDs are not decoded as
# accidental text. RE315/RE300 examples:
#   countryCode 0x4b55 -> bytes 4b 55 -> "KU", little-endian -> "UK"
#   specialId   0x5545 -> bytes 55 45 -> "UE", little-endian -> "EU"
HEX_BYTE_FIELDS = {
    "countrycode": "little",  # country/regulatory code, little-endian ASCII
    "specialid": "little",    # regional/special build code, little-endian ASCII
}


def split_error_and_data(text: str) -> tuple[str, str]:
    normalized = text.replace("\r\n", "\n")
    parts = normalized.split("\n", 1)
    if len(parts) == 1:
        return parts[0], ""
    code, data = parts
    while data.endswith("\n"):
        data = data[:-1]
    return code, data


def parse_mer_blocks(text: str) -> dict[str, Any]:
    """Parse code=2 MER block responses into fields and record lists."""
    code, data = split_error_and_data(text)
    result: dict[str, Any] = {"error_code": code, "blocks": [], "raw_data": data, "raw": text}
    if code != "00000":
        return result

    current: dict[str, Any] | None = None
    for raw_line in data.replace("\r\n", "\n").split("\n"):
        line = raw_line.rstrip("\r")
        if not line.strip():
            continue

        if line.startswith("id "):
            current = {"id": line[3:].strip(), "fields": {}, "records": {}, "lines": []}
            result["blocks"].append(current)
            continue

        if current is None:
            current = {"id": "", "fields": {}, "records": {}, "lines": []}
            result["blocks"].append(current)

        current["lines"].append(line)
        parts = line.split(None, 2)

        if len(parts) >= 3 and parts[1].isdigit():
            key = parts[0]
            idx = int(parts[1])
            value = parts[2]
            current["fields"].setdefault(key, {})[idx] = value
            current["records"].setdefault(idx, {})[key] = value
            continue

        if len(parts) >= 2:
            key = parts[0]
            value = line[len(key):].strip()
            current["fields"][key] = value
            continue

        current["fields"][parts[0]] = ""

    for block in result["blocks"]:
        block["records_list"] = [block["records"][i] for i in sorted(block["records"])]
    return result


def parse_plain_response(text: str) -> dict[str, Any]:
    code, data = split_error_and_data(text)
    lines = [x for x in data.replace("\r\n", "\n").split("\n") if x.strip()]
    fields: dict[str, str] = {}
    for line in lines:
        parts = line.split(None, 1)
        if len(parts) == 2:
            fields[parts[0]] = parts[1]
        elif len(parts) == 1:
            fields[parts[0]] = ""
    return {"error_code": code, "fields": fields, "lines": lines, "raw_data": data, "raw": text}


def find_block(parsed: dict[str, Any], prefix: str) -> dict[str, Any] | None:
    for block in parsed.get("blocks", []):
        if block.get("id", "").startswith(prefix):
            return block
    return None


def coalesce(rec: dict[str, Any], *keys: str, default: str = "") -> str:
    for key in keys:
        if key in rec and rec[key] not in {None, ""}:
            return str(rec[key])
    return default


def norm_mac(mac: str) -> str:
    return (mac or "").strip().lower().replace(":", "-")


def is_zero_mac(mac: str) -> bool:
    mac = norm_mac(mac)
    return mac in {"", "00-00-00-00-00-00", "00:00:00:00:00:00"}


def is_zero_ip(ip: str) -> bool:
    return (ip or "").strip() in {"", "0.0.0.0"}


def is_truthy_online(value: str | None) -> bool:
    if value is None:
        return True
    return str(value).strip().lower() in {"1", "true", "yes", "online"}


def is_valid_connected_record(rec: dict[str, Any]) -> bool:
    ip = coalesce(rec, "ip", "IP")
    mac = coalesce(rec, "mac", "MAC")
    online = rec.get("online", rec.get("Online"))
    if is_zero_ip(ip) or is_zero_mac(mac):
        return False
    return is_truthy_online(None if online is None else str(online))


def is_device_like_record(rec: dict[str, Any]) -> bool:
    keys = {str(k).lower() for k in rec.keys()}
    return bool(keys.intersection({"mac", "ip", "name", "hostname", "online", "devtype", "type", "hmac", "hname"}))


def human(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    if "%" in text:
        try:
            return unquote(text)
        except Exception:
            return text
    return text




def _is_printable_ascii(data: bytes) -> bool:
    return bool(data) and all(32 <= b <= 126 for b in data)


def hex_bytes_from_value(value: Any) -> bytes | None:
    """Return bytes for strings like 0x4b55, or None if not byte-shaped hex."""
    text = str(value).strip()
    if not text.lower().startswith("0x"):
        return None
    hex_part = text[2:].strip()
    if not hex_part or any(ch not in "0123456789abcdefABCDEF" for ch in hex_part):
        return None
    if len(hex_part) % 2:
        hex_part = "0" + hex_part
    try:
        return bytes.fromhex(hex_part)
    except ValueError:
        return None


def decode_hex_ascii(value: Any, *, byte_order: str = "normal") -> str | None:
    """Decode byte-shaped hex to printable ASCII.

    ``byte_order='little'`` reverses the byte order before decoding, which is how
    the RE-series UI stores some two-character region/country codes.
    """
    data = hex_bytes_from_value(value)
    if data is None:
        return None
    if byte_order == "little":
        data = data[::-1]
    if not _is_printable_ascii(data):
        return None
    return data.decode("ascii", errors="strict")


def hex_field_annotation(key: str, value: Any) -> str | None:
    """Return a friendly annotation for known byte-coded hex fields."""
    mode = HEX_BYTE_FIELDS.get(str(key).lower())
    if not mode:
        return None
    decoded = decode_hex_ascii(value, byte_order=mode)
    if not decoded:
        return None
    raw_ascii = decode_hex_ascii(value, byte_order="normal")
    if raw_ascii and raw_ascii != decoded:
        return f"{decoded} (hex bytes {raw_ascii}, little-endian)"
    return decoded


def display_value(key: str, value: Any, *, decode_hex: bool = True) -> str:
    """Human/redacted-display helper used by CLI and GUI text renderers."""
    base = human(value)
    if decode_hex:
        annotation = hex_field_annotation(key, value)
        if annotation:
            return f"{base} -> {annotation}"
    return base


def redact_scalar(key: str, value: Any, show_secrets: bool = False) -> Any:
    if show_secrets:
        return value
    if str(key).lower() in SECRET_KEYS:
        if value in {None, ""}:
            return value
        return "<redacted>"
    return value


def redact_data(value: Any, show_secrets: bool = False, current_key: str = "") -> Any:
    if show_secrets:
        return value
    if isinstance(value, dict):
        return {k: redact_data(v, show_secrets=show_secrets, current_key=str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_data(v, show_secrets=show_secrets, current_key=current_key) for v in value]
    return redact_scalar(current_key, value, show_secrets=show_secrets)


def safe_copy(data: Any, show_secrets: bool = False) -> Any:
    return redact_data(deepcopy(data), show_secrets=show_secrets)
