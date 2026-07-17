from tplink_inspector.parsing import safe_copy
from tplink_inspector.reports import render_fields


def test_safe_copy_redacts_sensitive_fields_by_default():
    data = {
        "token": "abc123",
        "cPassWD": "wifi-password",
        "cPskSecret": "wifi-secret",
        "cUsrPIN": "12345678",
        "deviceId": "device-id",
        "safe": "visible",
    }
    redacted = safe_copy(data)
    assert redacted["token"] == "<redacted>"
    assert redacted["cPassWD"] == "<redacted>"
    assert redacted["cPskSecret"] == "<redacted>"
    assert redacted["cUsrPIN"] == "<redacted>"
    assert redacted["deviceId"] == "<redacted>"
    assert redacted["safe"] == "visible"


def test_show_secrets_preserves_sensitive_fields():
    data = {"token": "abc123"}
    assert safe_copy(data, show_secrets=True)["token"] == "abc123"


def test_render_fields_uses_redaction():
    text = "\n".join(render_fields({"cPskSecret": "wifi-secret", "modelName": "RE315"}))
    assert "wifi-secret" not in text
    assert "<redacted>" in text
    assert "RE315" in text
