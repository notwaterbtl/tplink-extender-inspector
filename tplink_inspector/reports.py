"""Text and JSON report rendering."""
from __future__ import annotations

import json
from typing import Any

from .maps import FW_STATUS, GROUPS, MENU_OPS, MENU_READS
from .parsing import (
    coalesce,
    display_value,
    human,
    is_device_like_record,
    is_zero_ip,
    is_zero_mac,
    safe_copy,
)


def as_json(data: Any, *, show_secrets: bool = False) -> str:
    return json.dumps(safe_copy(data, show_secrets=show_secrets), indent=2, sort_keys=True)


def compact_record(rec: dict[str, Any], *, show_secrets: bool = False, decode_hex: bool = True) -> str:
    rec = safe_copy(rec, show_secrets=show_secrets)
    preferred = [
        "ip",
        "mac",
        "name",
        "DevType",
        "type",
        "online",
        "txRate",
        "rxRate",
        "aveRssi",
        "hName",
        "hMac",
        "hDevType",
        "status",
        "level",
        "msg",
    ]
    parts: list[str] = []
    used: set[str] = set()
    for key in preferred:
        if key in rec and str(rec[key]).strip():
            parts.append(f"{key}={display_value(key, rec[key], decode_hex=decode_hex)!r}")
            used.add(key)
    for key in sorted(rec):
        if key in used:
            continue
        value = rec[key]
        if str(value).strip():
            parts.append(f"{key}={display_value(key, value, decode_hex=decode_hex)!r}")
    return " ".join(parts) if parts else repr(rec)


def render_devices(devices: list[dict[str, Any]], *, show_secrets: bool = False, decode_hex: bool = True) -> str:
    lines = ["Connected devices", "-" * 80]
    if not devices:
        lines.append("Connected devices: 0")
        return "\n".join(lines)

    for idx, rec in enumerate(devices, 1):
        ip = coalesce(rec, "ip", "IP")
        mac = coalesce(rec, "mac", "MAC")
        name = coalesce(rec, "name", "hostname", "hostName")
        dtype = coalesce(rec, "DevType", "devType", "type")
        online = coalesce(rec, "online", "Online")
        tx = coalesce(rec, "txRate")
        rx = coalesce(rec, "rxRate")
        rssi = coalesce(rec, "aveRssi")
        lines.append(
            f"{idx:>3}. {name or '(unnamed)':<28} {ip:<15} {mac:<17} "
            f"type={dtype or '-'} online={online or '-'} tx={tx or '-'} rx={rx or '-'} rssi={rssi or '-'}"
        )
    lines.append("")
    lines.append(f"Connected devices: {len(devices)}")
    return "\n".join(lines)


def _field(fields: dict[str, Any], key: str, default: str = "", *, decode_hex: bool = True) -> str:
    return display_value(key, fields.get(key, default), decode_hex=decode_hex)


def render_summary(summary: dict[str, Any], *, show_secrets: bool = False, decode_hex: bool = True) -> str:
    summary = safe_copy(summary, show_secrets=show_secrets)
    dev = summary.get("device", {})
    lan = summary.get("lan", {})
    ops = summary.get("ops", {})
    high = summary.get("high_speed", {})
    fw = summary.get("firmware_status", {})
    led = summary.get("led", {})
    led_schedule = summary.get("led_schedule", {})
    cloud = summary.get("cloud", {})
    devices = summary.get("connected_devices", [])

    latest_flag = str(fw.get("latestFlag", "")).strip()
    if latest_flag == "1":
        firmware_state = "up to date"
    elif latest_flag == "0":
        firmware_state = "update may be available"
    else:
        status = str(fw.get("status", "")).strip()
        firmware_state = FW_STATUS.get(status, status or "unknown")

    led_state = "on" if str(led.get("enable", "")).strip() == "1" else "off"
    night = "enabled" if str(led_schedule.get("enable", "")).strip() == "1" else "disabled"
    night_range = f"{led_schedule.get('timeStart', '')}-{led_schedule.get('timeEnd', '')}".strip("-")
    cloud_state = "bound" if str(cloud.get("isBinded", "0")).strip() == "1" else "not bound"

    lines = ["Status summary", "-" * 80]
    lines.append(f"Target:          {summary.get('host', '')}")
    lines.append(f"Model:           {_field(dev, 'modelName', decode_hex=decode_hex) or '(unknown)'}")
    lines.append(f"Full name:       {_field(dev, 'fullName', decode_hex=decode_hex)}")
    lines.append(f"Firmware:        {_field(dev, 'softVer', decode_hex=decode_hex)}")
    lines.append(f"Hardware:        {_field(dev, 'hardVer', decode_hex=decode_hex)}")
    if dev.get('countryCode'):
        lines.append(f"Country code:    {_field(dev, 'countryCode', decode_hex=decode_hex)}")
    if dev.get('specialId'):
        lines.append(f"Special ID:      {_field(dev, 'specialId', decode_hex=decode_hex)}")
    lines.append(f"LAN IP:          {_field(lan, 'ip', decode_hex=decode_hex)}")
    lines.append(f"Gateway:         {_field(lan, 'gateway', decode_hex=decode_hex)}")
    lines.append(f"DNS:             {', '.join(lan.get('dns_list', []))}")
    lines.append(f"Clients:         {len(devices)}")
    lines.append(f"Firmware check:  {firmware_state}")
    lines.append(f"Cloud:           {cloud_state}")
    lines.append(f"LED:             {led_state}; night mode {night} {night_range}".rstrip())
    lines.append(f"High speed:      enable={high.get('enable', '')}, linkState={high.get('linkState', '')}")
    lines.append(f"EasyMesh:        {ops.get('emesh-enabled', '')} / {ops.get('emesh-status', '')}")
    lines.append(f"2.4 GHz:         WDS={ops.get('wds-status-2g', '')}, RSSI={ops.get('root-rssi-2g', '')}, channel={ops.get('channel-2g', '')}")
    lines.append(f"5 GHz:           WDS={ops.get('wds-status-5g', '')}, RSSI={ops.get('root-rssi-5g', '')}, channel={ops.get('channel-5g', '')}")
    lines.append(f"Gateway link:    {ops.get('lan-gateway-link', '')}")
    lines.append("")
    lines.append(render_devices(devices, show_secrets=show_secrets, decode_hex=decode_hex))
    return "\n".join(lines)


def should_print_records(block: dict[str, Any]) -> bool:
    records = block.get("records_list", [])
    if not records:
        return False
    keys: set[str] = set()
    for rec in records:
        keys.update(str(k).lower() for k in rec.keys())
    return bool(keys.intersection({"ip", "mac", "name", "online", "devtype", "type", "hmac", "hname"}))


def render_fields(fields: dict[str, Any], *, show_secrets: bool = False, decode_hex: bool = True) -> list[str]:
    out: list[str] = []
    fields = safe_copy(fields, show_secrets=show_secrets)
    for key, value in fields.items():
        if isinstance(value, dict):
            values = [value[i] for i in sorted(value)]
            non_empty = [x for x in values if str(x).strip() and str(x).strip() not in {"0.0.0.0", "00-00-00-00-00-00"}]
            preview = non_empty[:10] if non_empty else values[:10]
            suffix = f" ... ({len(values)} total)" if len(values) > 10 else ""
            out.append(f"{key}: {preview}{suffix}")
        else:
            out.append(f"{key}: {display_value(key, value, decode_hex=decode_hex)}")
    return out


def render_parsed_result(parsed: dict[str, Any], *, show_secrets: bool = False, decode_hex: bool = True) -> str:
    title = f"{parsed.get('name', 'result')}  code={parsed.get('code', '')}  payload={parsed.get('payload', '')!r}"
    lines = ["=" * 80, title]
    desc = parsed.get("description", "")
    if desc:
        lines.append(desc)
    lines.append(f"error_code={parsed.get('error_code', '')!r}")

    if parsed.get("error_code") != "00000":
        lines.append(str(parsed.get("raw", ""))[:4000])
        return "\n".join(lines)

    if "blocks" in parsed:
        if not parsed.get("blocks"):
            lines.append("(no blocks)")
            return "\n".join(lines)
        for block in parsed.get("blocks", []):
            lines.append("")
            lines.append(f"[{block.get('id', '')}]")
            records = block.get("records_list", [])
            if records and should_print_records(block):
                non_empty = []
                for rec in records:
                    if is_device_like_record(rec):
                        ip = coalesce(rec, "ip", "IP")
                        mac = coalesce(rec, "mac", "MAC", "hMac")
                        name = coalesce(rec, "name", "hostname", "hostName", "hName")
                        if is_zero_ip(ip) and is_zero_mac(mac) and not name:
                            continue
                    non_empty.append(rec)
                lines.append(f"records: {len(non_empty)}")
                for idx, rec in enumerate(non_empty[:100], 1):
                    lines.append(f"{idx:>3}. {compact_record(rec, show_secrets=show_secrets, decode_hex=decode_hex)}")
                if len(non_empty) > 100:
                    lines.append(f"... {len(non_empty) - 100} more records")
            else:
                lines.extend(render_fields(block.get("fields", {}), show_secrets=show_secrets, decode_hex=decode_hex))
        return "\n".join(lines)

    fields = parsed.get("fields", {})
    if fields:
        lines.extend(render_fields(fields, show_secrets=show_secrets, decode_hex=decode_hex))
    elif parsed.get("lines"):
        lines.extend(str(line) for line in parsed["lines"])
    else:
        lines.append(str(parsed.get("raw_data", "")))
    return "\n".join(lines)


def render_menu_map() -> str:
    lines = ["Read groups:"]
    for group, names in GROUPS.items():
        lines.append(f"  --{group:<14} {', '.join(names)}")
    lines.append("")
    lines.append("Named code=2 reads:")
    for name, spec in MENU_READS.items():
        lines.append(f"  {name:<22} code={spec['code']} payload={spec['payload']!r}  {spec['desc']}")
    lines.append("")
    lines.append("Named code=0 instructions:")
    for name, spec in MENU_OPS.items():
        lines.append(f"  {name:<22} code={spec['code']} payload={spec['payload']!r}  {spec['desc']}")
    return "\n".join(lines)


def render_upgrade_result(data: dict[str, Any], *, show_secrets: bool = False, decode_hex: bool = True) -> str:
    lines = ["Firmware upgrade check", "-" * 80]
    for step in data.get("steps", []):
        lines.append(render_parsed_result(step, show_secrets=show_secrets, decode_hex=decode_hex))
        lines.append("")
    result = data.get("result") or {}
    lines.append("Final online-upgrade result")
    lines.append(render_parsed_result(result, show_secrets=show_secrets, decode_hex=decode_hex))
    return "\n".join(lines)
