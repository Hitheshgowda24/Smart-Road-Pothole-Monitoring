from datetime import UTC, datetime, timedelta

import pytest

from backend.app.security import TokenError, create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_is_salted_and_verifies():
    first = hash_password("a-secure-password")
    second = hash_password("a-secure-password")
    assert first != second
    assert verify_password("a-secure-password", first)
    assert not verify_password("wrong-password", first)


def test_jwt_detects_tampering():
    token = create_access_token(1, "admin", "secret", 5)
    assert decode_access_token(token, "secret")["sub"] == "1"
    with pytest.raises(TokenError):
        decode_access_token(token + "x", "secret")
