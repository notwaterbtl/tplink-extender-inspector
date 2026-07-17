"""Client for TP-Link RE-series local web UI."""
from __future__ import annotations

import hashlib
import ipaddress
import re
import socket
import time
from dataclasses import dataclass
from typing import Any, Callable

import requests

from .crypto import (
    aes_decrypt_b64,
    aes_encrypt_b64,
    browser_aes_key_string,
    js_encode_uri_component,
    rsa_encrypt_hex,
    tp_encrypt,
)
from .maps import FW_FINAL_STATUSES, FW_STATUS, HTTP_CLIENT, MENU_OPS, MENU_READS, STATUS_OPS
from .parsing import (
    coalesce,
    find_block,
    is_valid_connected_record,
    norm_mac,
    parse_mer_blocks,
    parse_plain_response,
)

LogFn = Callable[[str], None]


class TPLinkError(RuntimeError):
    """Base exception for user-facing TP-Link errors."""


class SafetyError(TPLinkError):
    """Raised when a target does not pass local/private-network safety checks."""


@dataclass
class SessionInfo:
    token: str
    lgkey: str
    aes_key: str
    seq: int
    password_hash: str


class TPLinkClient:
    """Authenticated local web-UI client.

    The client intentionally defaults to private-network targets only. Passing
    ``allow_public_target=True`` is required before it will connect to a public
    IP/hostname.
    """

    def __init__(
        self,
        host: str,
        *,
        timeout: int = 10,
        debug: bool = False,
        show_secrets: bool = False,
        allow_public_target: bool = False,
        log: LogFn | None = None,
    ):
        self.host = self._normalize_host(host)
        self.base = f"http://{self.host}"
        self.timeout = timeout
        self.debug = debug
        self.show_secrets = show_secrets
        self.log = log or (lambda msg: None)

        self._assert_safe_target(allow_public_target=allow_public_target)

        self.token: str | None = None
        self.lgkey: str | None = None
        self.aes_key_string: str | None = None
        self.seq: int | None = None
        self.ee: str | None = None
        self.nn: str | None = None
        self.password_hash: str | None = None

        self.session = requests.Session()
        self.session.headers.update(
            {
                "Host": self.host,
                "Connection": "keep-alive",
                "Accept": "text/plain, */*; q=0.01",
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:152.0) Gecko/20100101 Firefox/152.0",
                "Content-Type": "text/plain;charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest",
                "Origin": self.base,
                "Referer": self.base + "/",
                "Accept-Encoding": "gzip, deflate",
                "Accept-Language": "en-GB,en;q=0.9",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
            }
        )

    @staticmethod
    def _normalize_host(host: str) -> str:
        value = host.strip().replace("http://", "").replace("https://", "").strip("/")
        if "/" in value:
            value = value.split("/", 1)[0]
        return value

    def _assert_safe_target(self, *, allow_public_target: bool) -> None:
        if allow_public_target:
            return

        host_no_port = self.host.split(":", 1)[0]
        try:
            ips = [ipaddress.ip_address(host_no_port)]
        except ValueError:
            try:
                infos = socket.getaddrinfo(host_no_port, None)
                ips = [ipaddress.ip_address(info[4][0]) for info in infos]
            except Exception as exc:
                raise SafetyError(
                    f"Could not resolve {self.host!r}. Use a private LAN IP, or pass --allow-public-target if this is intentional."
                ) from exc

        if not ips:
            raise SafetyError(f"Could not resolve {self.host!r}.")

        for ip in ips:
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                continue
            raise SafetyError(
                f"Refusing to connect to public target {ip}. This tool is for your own LAN devices. "
                "Use --allow-public-target only for an explicitly authorized target."
            )

    @staticmethod
    def lines(text: str) -> list[str]:
        return [x for x in text.replace("\r\n", "\n").split("\n") if x != ""]

    @staticmethod
    def explain_auth(lines: list[str]) -> str:
        if len(lines) < 2:
            return "unknown"
        status = lines[1]
        extra = lines[2] if len(lines) > 2 else ""
        label = HTTP_CLIENT.get(status, "UNKNOWN")
        return f"{status}={label}, extra={extra!r}"

    def secret(self, value: str | None) -> str:
        if self.show_secrets:
            return str(value)
        if value is None:
            return ""
        value = str(value)
        if len(value) <= 8:
            return "<redacted>"
        return value[:4] + "..." + value[-4:] + " <redacted>"

    def redact_url(self, url: str) -> str:
        if self.show_secrets:
            return url
        return re.sub(r"([?&]id=)[^&\s]+", r"\1<redacted>", url)

    def redact_body(self, body: str) -> str:
        if self.show_secrets:
            return body
        if body.startswith("set "):
            return "set <redacted RSA(AES key)>"
        if body.startswith("sign=") and "\r\ndata=" in body:
            data = body.split("\r\ndata=", 1)[1]
            return f"sign=<redacted signature>\\r\\ndata=<encrypted b64 len={len(data)}>"
        return body

    def _post(self, path: str, body: str = "") -> requests.Response:
        url = self.base + path
        if self.debug:
            self.log(f"[HTTP] POST {self.redact_url(url)}")
            self.log(f"[HTTP] body={self.redact_body(body)!r}")
        response = self.session.post(url, data=body.encode("utf-8"), timeout=self.timeout)
        if self.debug:
            self.log(f"[HTTP] status={response.status_code}")
            self.log(f"[HTTP] resp={response.text!r}")
        return response

    def _get(self, path: str) -> requests.Response:
        url = self.base + path
        if self.debug:
            self.log(f"[HTTP] GET {self.redact_url(url)}")
        response = self.session.get(url, timeout=self.timeout)
        if self.debug:
            self.log(f"[HTTP] status={response.status_code}")
        return response

    def warmup(self) -> None:
        self._get("/")
        self.log("Warmup OK")

    def gdpr_enable(self) -> None:
        response = self._post("/?code=16&asyn=0", "enable")
        lines = self.lines(response.text)
        if response.status_code == 200 and lines and lines[0] == "00000":
            self.log("GDPR enable OK")
            return
        raise TPLinkError(f"GDPR enable failed: status={response.status_code}, raw={response.text!r}, lines={lines}")

    def get_auth_challenge(self) -> tuple[str, str]:
        response = self._post("/?code=7&asyn=1", "")
        lines = self.lines(response.text)
        if len(lines) >= 5 and lines[0] == "00007":
            seed1 = lines[3]
            seed2 = lines[4]
            self.log("Auth challenge OK")
            if self.debug:
                self.log(f"decoded: {self.explain_auth(lines)}")
                self.log(f"seed1={seed1!r}")
                self.log(f"seed2={seed2!r}")
            return seed1, seed2
        raise TPLinkError(f"Unexpected auth challenge: status={response.status_code}, raw={response.text!r}, lines={lines}")

    def gdpr_get_params(self) -> None:
        response = self._post("/?code=16&asyn=0", "get")
        lines = self.lines(response.text)
        if len(lines) < 4 or lines[0] != "00000":
            raise TPLinkError(f"GDPR get failed: status={response.status_code}, raw={response.text!r}, lines={lines}")
        self.ee = lines[1]
        self.nn = lines[2]
        self.seq = int(lines[3])
        self.log("GDPR params OK")
        if self.debug:
            self.log(f"ee={self.ee}")
            self.log(f"nn={self.nn}")
            self.log(f"seq={self.seq}")

    def local_login(self, raw_password: str, seed1: str, seed2: str, *, password_is_lgkey: bool = False) -> None:
        self.lgkey = raw_password if password_is_lgkey else tp_encrypt(raw_password)
        self.password_hash = hashlib.sha256(("admin" + raw_password).encode("utf-8")).hexdigest()
        self.token = tp_encrypt(seed1, self.lgkey, seed2)
        encoded_token = js_encode_uri_component(self.token)
        self.log("Computed lgkey + login token")
        if self.debug:
            self.log(f"lgkey={self.secret(self.lgkey)}")
            self.log(f"token={self.secret(self.token)}")
            self.log(f"encoded_token={self.secret(encoded_token)}")
            self.log(f"encryptorHash={self.secret(self.password_hash)}")

        response = self._post(f"/?code=7&asyn=0&id={encoded_token}", "")
        lines = self.lines(response.text)
        if response.status_code == 200 and lines and lines[0] == "00000":
            self.log("Local login OK")
            return
        if response.status_code == 401:
            raise TPLinkError(f"Local login failed: {self.explain_auth(lines)}; raw={response.text!r}")
        raise TPLinkError(f"Local login failed: status={response.status_code}, raw={response.text!r}, lines={lines}")

    def gdpr_set_params(self) -> None:
        if not self.token or not self.aes_key_string or not self.nn or not self.ee:
            raise TPLinkError("Cannot sync AES params before login/RSA setup.")
        encoded_aes = rsa_encrypt_hex(self.aes_key_string, self.nn, self.ee)
        encoded_token = js_encode_uri_component(self.token)
        response = self._post(f"/?code=16&asyn=0&id={encoded_token}", "set " + encoded_aes)
        lines = self.lines(response.text)
        if response.status_code == 200 and lines and lines[0] == "00000":
            self.log("GDPR AES sync OK")
            return
        if response.status_code == 401:
            raise TPLinkError(f"GDPR AES sync failed: {self.explain_auth(lines)}; raw={response.text!r}")
        raise TPLinkError(f"GDPR AES sync failed: status={response.status_code}, raw={response.text!r}, lines={lines}")

    def login(self, raw_password: str, *, password_is_lgkey: bool = False) -> SessionInfo:
        self.warmup()
        self.gdpr_enable()
        seed1, seed2 = self.get_auth_challenge()
        self.gdpr_get_params()
        self.aes_key_string = browser_aes_key_string()
        if self.debug:
            self.log(f"aes_key_string={self.secret(self.aes_key_string)}")
        self.local_login(raw_password, seed1, seed2, password_is_lgkey=password_is_lgkey)
        self.gdpr_set_params()
        self.log("Session OK")
        return SessionInfo(
            token=self.token or "",
            lgkey=self.lgkey or "",
            aes_key=self.aes_key_string or "",
            seq=self.seq or 0,
            password_hash=self.password_hash or "",
        )

    def _signature(self, seq_value: int) -> str:
        if not self.aes_key_string or not self.nn or not self.ee:
            raise TPLinkError("No crypto session established.")
        payload = f"{self.aes_key_string}&s={seq_value}"
        sign = ""
        pos = 0
        while pos < len(payload):
            sign += rsa_encrypt_hex(payload[pos : pos + 53], self.nn, self.ee)
            pos += 53
        return sign

    def _encrypt_payload(self, plaintext: str) -> str:
        if self.seq is None or not self.aes_key_string:
            raise TPLinkError("No crypto session established.")
        encrypted = aes_encrypt_b64(plaintext, self.aes_key_string)
        sign = self._signature(self.seq + len(encrypted))
        return f"sign={sign}\r\ndata={encrypted}"

    def encrypted_post(self, code: int, plaintext: str, *, asyn: int = 0) -> str:
        if not self.token:
            raise TPLinkError("Not logged in.")
        encoded_token = js_encode_uri_component(self.token)
        body = self._encrypt_payload(plaintext)
        response = self._post(f"/?code={code}&asyn={asyn}&id={encoded_token}", body)
        if response.status_code == 401:
            lines = self.lines(response.text)
            raise TPLinkError(f"Encrypted request got 401. {self.explain_auth(lines)}; raw={response.text!r}")
        if response.status_code == 403:
            raise TPLinkError(f"Encrypted request got 403. code={code}, payload={plaintext!r}")
        if response.status_code != 200:
            raise TPLinkError(f"Encrypted request failed. code={code}, status={response.status_code}, raw={response.text!r}")
        raw = response.text.strip()
        try:
            if not self.aes_key_string:
                raise TPLinkError("No AES key.")
            return aes_decrypt_b64(raw, self.aes_key_string)
        except Exception:
            return response.text

    def read_named(self, name: str) -> dict[str, Any]:
        if name in MENU_READS:
            return self.read_spec(name, MENU_READS[name])
        if name in MENU_OPS:
            return self.read_spec(name, MENU_OPS[name])
        raise KeyError(f"Unknown menu/op name: {name}")

    def read_spec(self, name: str, spec: dict[str, Any]) -> dict[str, Any]:
        code = int(spec["code"])
        payload = str(spec["payload"])
        text = self.encrypted_post(code, payload)
        parsed = parse_mer_blocks(text) if code == 2 else parse_plain_response(text)
        parsed["name"] = name
        parsed["code"] = code
        parsed["payload"] = payload
        parsed["description"] = spec.get("desc", "")
        return parsed

    def read_raw(self, code: int, payload: str) -> dict[str, Any]:
        text = self.encrypted_post(code, payload)
        parsed = parse_mer_blocks(text) if code == 2 else parse_plain_response(text)
        parsed["name"] = "raw"
        parsed["code"] = code
        parsed["payload"] = payload
        parsed["description"] = "raw request"
        return parsed

    def get_connected_devices(self) -> list[dict[str, Any]]:
        parsed = self.read_named("clients")
        records: list[dict[str, Any]] = []
        for block in parsed.get("blocks", []):
            if block.get("id", "").startswith("13|"):
                records.extend(block.get("records_list", []))
        dedup: dict[str, dict[str, Any]] = {}
        for rec in records:
            if not is_valid_connected_record(rec):
                continue
            mac = norm_mac(coalesce(rec, "mac", "MAC"))
            ip = coalesce(rec, "ip", "IP")
            name = coalesce(rec, "name", "hostname", "hostName")
            key = mac or ip or name
            dedup[key] = rec
        return list(dedup.values())

    @staticmethod
    def _one_line_op(parsed: dict[str, Any] | None) -> str:
        if not parsed:
            return ""
        if parsed.get("error_code") != "00000":
            return str(parsed.get("raw", "")).strip()
        lines = parsed.get("lines", [])
        if len(lines) == 1:
            return str(lines[0])
        if parsed.get("fields"):
            return ", ".join(f"{k}={v}" for k, v in parsed["fields"].items())
        return str(parsed.get("raw_data", "")).strip()

    def get_status_summary(self) -> dict[str, Any]:
        results: dict[str, Any] = {}
        for name in ["device-info", "lan", "wireless-all", "high-speed", "firmware", "led", "cloud"]:
            try:
                results[name] = self.read_named(name)
            except Exception as exc:
                results[name] = {"error": str(exc)}

        op_results: dict[str, Any] = {}
        for name in STATUS_OPS:
            try:
                op_results[name] = self.read_named(name)
            except Exception as exc:
                op_results[name] = {"error": str(exc)}

        dev_block = find_block(results.get("device-info", {}), "0|") or {"fields": {}}
        lan_block = find_block(results.get("lan", {}), "4|") or {"fields": {}}
        high_block = find_block(results.get("high-speed", {}), "122|") or {"fields": {}}
        fw_block = find_block(results.get("firmware", {}), "66|") or {"fields": {}}
        led_block = find_block(results.get("led", {}), "112|") or {"fields": {}}
        led_sched = find_block(results.get("led", {}), "113|") or {"fields": {}}
        cloud_block = find_block(results.get("cloud", {}), "68|") or {"fields": {}}

        lan_fields = lan_block.get("fields", {})
        dns = lan_fields.get("dns", {})
        dns_list = [dns[i] for i in sorted(dns)] if isinstance(dns, dict) else []

        devices = self.get_connected_devices()
        return {
            "host": self.host,
            "device": dev_block.get("fields", {}),
            "lan": {**lan_fields, "dns_list": dns_list},
            "ops": {name: self._one_line_op(op_results.get(name)) for name in STATUS_OPS},
            "high_speed": high_block.get("fields", {}),
            "firmware_status": fw_block.get("fields", {}),
            "led": led_block.get("fields", {}),
            "led_schedule": led_sched.get("fields", {}),
            "cloud": cloud_block.get("fields", {}),
            "connected_devices": devices,
        }

    def read_group(self, group_names: list[str]) -> list[dict[str, Any]]:
        return [self.read_named(name) for name in group_names]

    def check_firmware_upgrade(self, *, timeout: int = 25, interval: float = 1.0) -> dict[str, Any]:
        steps: list[dict[str, Any]] = []
        steps.append(self.read_named("online-test"))
        steps.append(self.read_named("cloud-basic"))
        steps.append(self.read_named("firmware-check"))

        deadline = time.time() + max(1, timeout)
        last = None
        while True:
            parsed = self.read_named("online-upgrade")
            last = parsed
            fields = (find_block(parsed, "66|") or {"fields": {}}).get("fields", {})
            status = str(fields.get("status", "")).strip()
            if status in FW_FINAL_STATUSES or time.time() >= deadline:
                break
            time.sleep(interval)

        return {
            "steps": steps,
            "result": last,
            "status_map": FW_STATUS,
        }
