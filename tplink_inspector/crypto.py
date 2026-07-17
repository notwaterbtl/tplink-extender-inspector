"""TP-Link local web UI crypto/obfuscation helpers."""
from __future__ import annotations

import base64
import random
import time
from urllib.parse import quote

try:
    from Crypto.Cipher import AES, PKCS1_v1_5
    from Crypto.PublicKey import RSA
except Exception as crypto_import_error:  # pragma: no cover - environment dependent
    try:
        from Cryptodome.Cipher import AES, PKCS1_v1_5  # type: ignore
        from Cryptodome.PublicKey import RSA  # type: ignore
    except Exception as cryptodomex_import_error:  # pragma: no cover - environment dependent
        raise ModuleNotFoundError(
            "Missing crypto dependency. Install the project dependencies with:\n"
            "  python3 -m pip install -r requirements.txt\n\n"
            "This provides pycryptodome, which exposes the required Crypto.* modules. "
            "If you are using a system-managed Python, create a virtual environment first."
        ) from cryptodomex_import_error

TP_DICT = (
    "yLwVl0zKqws7LgKPRQ84Mdt708T1qQ3Ha7xv3H7NyU84p21BriUWBU43odz3iP4rBL3cD02KZciX"
    "TysVXiV8ngg6vL48rPJyAUw0HurW20xqxv9aYb4M9wK1Ae0wlro510qXeU07kV57fQMc8L6aLgML"
    "wygtc0F10a0Dg70TOoouyFhdysuRMO51yY5ZlOZZLEal1h0t9YQW0Ko7oBwmCAHoic4HYbUyVeU3"
    "sfQ1xtXcPcf1aT303wAQhv66qzW"
)


def js_encode_uri_component(value: str) -> str:
    """Match JavaScript encodeURIComponent's safe characters."""
    return quote(value, safe="-_.!~*'()")


def tp_encrypt(input1: str, input2: str = "RDpbLfCPsJZ7fiv", input3: str = TP_DICT) -> str:
    """Port of TP-Link's $.su.encrypt helper.

    One argument produces the local-storage style ``lgkey``. Three arguments
    produce the challenge-response login token.
    """
    output: list[str] = []
    len1 = len(input1)
    len2 = len(input2)
    length = max(len1, len2)
    dict_len = len(input3)

    for index in range(length):
        cl = 0xBB
        cr = 0xBB

        if index >= len1:
            cr = ord(input2[index])
        elif index >= len2:
            cl = ord(input1[index])
        else:
            cl = ord(input1[index])
            cr = ord(input2[index])

        output.append(input3[(cl ^ cr) % dict_len])

    return "".join(output)


def pkcs7_pad(data: bytes, block_size: int = 16) -> bytes:
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len]) * pad_len


def pkcs7_unpad(data: bytes) -> bytes:
    if not data:
        return data
    pad_len = data[-1]
    if pad_len < 1 or pad_len > 16:
        return data
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        return data
    return data[:-pad_len]


def browser_aes_key_string() -> str:
    """Generate the same shape of AES key string the browser stores."""

    def one() -> str:
        ms = str(int(time.time() * 1000))
        rnd = str(random.random() * 1000000000)
        return (ms + rnd)[:16]

    return f"k={one()}&i={one()}"


def parse_aes_key_string(aes_key_string: str) -> tuple[bytes, bytes]:
    parts: dict[str, str] = {}
    for item in aes_key_string.split("&"):
        if "=" not in item:
            continue
        key, value = item.split("=", 1)
        parts[key] = value

    key = parts.get("k")
    iv = parts.get("i")
    if not key or not iv:
        raise ValueError(f"Bad AES key string: {aes_key_string!r}")
    if len(key) != 16:
        raise ValueError(f"AES key must be 16 chars, got {len(key)}: {key!r}")
    if len(iv) != 16:
        raise ValueError(f"AES IV must be 16 chars, got {len(iv)}: {iv!r}")
    return key.encode("utf-8"), iv.encode("utf-8")


def rsa_encrypt_hex(plaintext: str, modulus_hex: str, exponent_hex: str) -> str:
    n = int(modulus_hex, 16)
    e = int(exponent_hex, 16)
    pub = RSA.construct((n, e))
    cipher = PKCS1_v1_5.new(pub)
    encrypted = cipher.encrypt(plaintext.encode("utf-8"))
    return encrypted.hex().rjust(len(modulus_hex), "0")


def aes_encrypt_b64(plaintext: str, aes_key_string: str) -> str:
    key, iv = parse_aes_key_string(aes_key_string)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    encrypted = cipher.encrypt(pkcs7_pad(plaintext.encode("utf-8"), 16))
    return base64.b64encode(encrypted).decode("ascii")


def aes_decrypt_b64(ciphertext_b64: str, aes_key_string: str) -> str:
    key, iv = parse_aes_key_string(aes_key_string)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    raw = base64.b64decode(ciphertext_b64.strip())
    decrypted = cipher.decrypt(raw)
    return pkcs7_unpad(decrypted).decode("utf-8", errors="replace")
