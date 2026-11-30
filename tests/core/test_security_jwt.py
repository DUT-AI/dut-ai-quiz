from datetime import timedelta

from core.security import create_access_token, decode_access_token


def test_create_and_decode_access_token_roundtrip() -> None:
    token = create_access_token(
        {"sub": "42", "role": "ADMIN"},
        expires_delta=timedelta(minutes=5),
    )
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "42"
    assert payload["role"] == "ADMIN"
    assert payload["token_use"] == "access"


def test_decode_invalid_or_expired_token_returns_none() -> None:
    assert decode_access_token("not.a.valid.jwt") is None
    expired = create_access_token({"sub": "1"}, expires_delta=timedelta(seconds=-10))
    assert decode_access_token(expired) is None
