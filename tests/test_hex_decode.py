from tplink_inspector.parsing import decode_hex_ascii, display_value, hex_field_annotation
from tplink_inspector.reports import render_fields, render_summary


def test_decode_hex_ascii_normal_and_little_endian():
    assert decode_hex_ascii("0x4b55") == "KU"
    assert decode_hex_ascii("0x4b55", byte_order="little") == "UK"


def test_known_country_code_annotation():
    assert hex_field_annotation("countryCode", "0x4b55") == "UK (hex bytes KU, little-endian)"
    assert display_value("countryCode", "0x4b55") == "0x4b55 -> UK (hex bytes KU, little-endian)"


def test_render_fields_decodes_known_hex_fields_only():
    text = "\n".join(render_fields({"countryCode": "0x4b55", "prodId": "0x3150001"}))
    assert "countryCode: 0x4b55 -> UK" in text
    assert "prodId: 0x3150001" in text
    assert "->" not in text.split("prodId:", 1)[1]


def test_summary_includes_country_and_special_id():
    summary = {
        "host": "192.168.1.121",
        "device": {
            "modelName": "RE315",
            "fullName": "TP-Link%20Wireless%20Extender%20RE315",
            "softVer": "1.1.0%20Build%20250829%20Rel.52371n",
            "hardVer": "%20RE315%201.0",
            "countryCode": "0x4b55",
            "specialId": "0x5545",
        },
        "lan": {"ip": "192.168.1.121", "gateway": "192.168.1.254", "dns_list": ["1.1.1.1"]},
        "ops": {},
        "high_speed": {},
        "firmware_status": {"latestFlag": "1"},
        "led": {},
        "led_schedule": {},
        "cloud": {},
        "connected_devices": [],
    }
    text = render_summary(summary)
    assert "Country code:    0x4b55 -> UK" in text
    assert "Special ID:      0x5545 -> EU" in text
