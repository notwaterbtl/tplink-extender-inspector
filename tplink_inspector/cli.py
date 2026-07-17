"""Command-line interface."""
from __future__ import annotations

import argparse
import getpass
import time
from typing import Any

from . import __version__
from .io import install_output_tee
from .maps import GROUPS
from .reports import (
    as_json,
    render_devices,
    render_menu_map,
    render_parsed_result,
    render_summary,
    render_upgrade_result,
)


COMMANDS = [
    "devices",
    "summary",
    "wifi",
    "network",
    "time",
    "system",
    "firmware",
    "check-upgrade",
    "access",
    "led",
    "power",
    "cloud",
    "logs",
    "usage",
    "all",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tplink-inspector",
        description="Read-only TP-Link RE-series extender inspector for your own LAN devices.",
    )
    parser.add_argument("--ip", action="append", help="Target LAN IP. Repeat for multiple extenders.")
    parser.add_argument("--password", help="Raw local web admin password. Omit to prompt securely.")
    parser.add_argument("--password-is-lgkey", action="store_true", help="Treat --password/input as browser localStorage lgkey.")
    parser.add_argument("--allow-public-target", action="store_true", help="Override the private-IP safety guard. Use only with authorization.")
    parser.add_argument("--debug", action="store_true", help="Print HTTP-level debug logs with secrets redacted by default.")
    parser.add_argument("--show-secrets", action="store_true", help="Do not redact tokens, Wi-Fi secrets, device IDs, or PINs in output.")
    parser.add_argument("--no-decode-hex", action="store_true", help="Do not annotate known byte-coded hex fields such as countryCode/specialId in text output.")
    parser.add_argument("--save-output", help="Save a copy of terminal output to this file.")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format for structured commands.")
    parser.add_argument("--watch", type=float, help="Repeat --devices/--summary every N seconds.")
    parser.add_argument("--upgrade-timeout", type=int, default=25, help="Seconds to poll --check-upgrade. Default: 25.")
    parser.add_argument("--doctor", action="store_true", help="Check Python dependencies, Tkinter, and display environment, then exit.")
    parser.add_argument("--version", action="version", version=f"tplink-extender-inspector {__version__}")

    group = parser.add_mutually_exclusive_group()
    group.add_argument("--devices", action="store_true", help="Show connected devices. Default if no command is given.")
    group.add_argument("--summary", action="store_true", help="Show concise device/network/wireless/client summary.")
    group.add_argument("--wifi", action="store_true", help="Show wireless blocks.")
    group.add_argument("--network", action="store_true", help="Show LAN/DHCP blocks.")
    group.add_argument("--time", action="store_true", help="Show current time/timezone/DST blocks.")
    group.add_argument("--system", action="store_true", help="Show device/system/admin blocks.")
    group.add_argument("--firmware", action="store_true", help="Show firmware/upgrade/auto-update blocks.")
    group.add_argument("--check-upgrade", action="store_true", help="Trigger safe online firmware-version check. Does not install firmware.")
    group.add_argument("--access", action="store_true", help="Show access-control blocks.")
    group.add_argument("--led", action="store_true", help="Show LED blocks.")
    group.add_argument("--power", action="store_true", help="Show power/reboot schedule blocks.")
    group.add_argument("--cloud", action="store_true", help="Show TP-Link cloud status.")
    group.add_argument("--logs", action="store_true", help="Show system log blocks.")
    group.add_argument("--usage", action="store_true", help="Show usage-statistics block.")
    group.add_argument("--all", action="store_true", help="Dump every known read-only block.")
    group.add_argument("--list-menu-map", action="store_true", help="List known menu/API mappings and exit.")

    parser.add_argument("--read-name", help="Run a named read/op from --list-menu-map.")
    parser.add_argument("--read", help="Run raw encrypted code=2 payload, e.g. '13|1,0,0'.")
    parser.add_argument("--op", help="Run raw encrypted code=0 instruction, e.g. 'wlan channel 5g'.")
    return parser


def selected_command(args: argparse.Namespace) -> str:
    if args.read_name:
        return "read-name"
    if args.read:
        return "read"
    if args.op:
        return "op"
    for command in COMMANDS:
        if getattr(args, command.replace("-", "_"), False):
            return command
    return "devices"


def make_client(args: argparse.Namespace, ip: str, password: str):
    from .client import TPLinkClient

    client = TPLinkClient(
        ip,
        debug=args.debug,
        show_secrets=args.show_secrets,
        allow_public_target=args.allow_public_target,
        log=lambda msg: print(msg),
    )
    client.login(password, password_is_lgkey=args.password_is_lgkey)
    return client


def run_once(args: argparse.Namespace, ip: str, password: str) -> Any:
    command = selected_command(args)
    decode_hex = not args.no_decode_hex
    client = make_client(args, ip, password)

    if command == "devices":
        devices = client.get_connected_devices()
        print(as_json(devices, show_secrets=args.show_secrets) if args.format == "json" else render_devices(devices, show_secrets=args.show_secrets, decode_hex=decode_hex))
        return devices

    if command == "summary":
        summary = client.get_status_summary()
        print(as_json(summary, show_secrets=args.show_secrets) if args.format == "json" else render_summary(summary, show_secrets=args.show_secrets, decode_hex=decode_hex))
        return summary

    if command == "read-name":
        parsed = client.read_named(args.read_name)
        print(as_json(parsed, show_secrets=args.show_secrets) if args.format == "json" else render_parsed_result(parsed, show_secrets=args.show_secrets, decode_hex=decode_hex))
        return parsed

    if command == "read":
        parsed = client.read_raw(2, args.read)
        print(as_json(parsed, show_secrets=args.show_secrets) if args.format == "json" else render_parsed_result(parsed, show_secrets=args.show_secrets, decode_hex=decode_hex))
        return parsed

    if command == "op":
        parsed = client.read_raw(0, args.op)
        print(as_json(parsed, show_secrets=args.show_secrets) if args.format == "json" else render_parsed_result(parsed, show_secrets=args.show_secrets, decode_hex=decode_hex))
        return parsed

    if command == "check-upgrade":
        result = client.check_firmware_upgrade(timeout=args.upgrade_timeout)
        print(as_json(result, show_secrets=args.show_secrets) if args.format == "json" else render_upgrade_result(result, show_secrets=args.show_secrets, decode_hex=decode_hex))
        return result

    group_name = "status" if command == "summary" else command
    names = GROUPS.get(group_name)
    if names is None:
        raise ValueError(f"Unknown command/group: {command}")
    results = client.read_group(names)
    if args.format == "json":
        print(as_json(results, show_secrets=args.show_secrets))
    else:
        for parsed in results:
            print(render_parsed_result(parsed, show_secrets=args.show_secrets, decode_hex=decode_hex))
            print()
    return results


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    tee_file = install_output_tee(args.save_output)
    try:
        if args.doctor:
            from .doctor import main as doctor_main
            return doctor_main()

        if args.list_menu_map:
            print(render_menu_map())
            return 0

        if not args.ip:
            parser.error("--ip is required unless using --list-menu-map")

        password = args.password or getpass.getpass("Local web admin password: ")

        if args.watch and selected_command(args) not in {"devices", "summary"}:
            parser.error("--watch is only supported with --devices or --summary")

        while True:
            for index, ip in enumerate(args.ip, 1):
                if len(args.ip) > 1:
                    print("=" * 80)
                    print(f"Target {index}/{len(args.ip)}: {ip}")
                run_once(args, ip, password)
                print()
            if not args.watch:
                break
            time.sleep(max(1.0, args.watch))
        return 0
    finally:
        if tee_file:
            tee_file.close()


if __name__ == "__main__":
    raise SystemExit(main())
