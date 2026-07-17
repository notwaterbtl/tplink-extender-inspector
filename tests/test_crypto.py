import pytest

try:
    from tplink_inspector.crypto import tp_encrypt
except ModuleNotFoundError as exc:  # pragma: no cover - dependency/environment dependent
    pytest.skip(str(exc), allow_module_level=True)


def test_tp_encrypt_is_deterministic():
    assert tp_encrypt("password") == tp_encrypt("password")


def test_tp_encrypt_one_arg_returns_string():
    assert isinstance(tp_encrypt("password"), str)
    assert len(tp_encrypt("password")) == len("RDpbLfCPsJZ7fiv")
