"""Stdlib-backed password, JWT, and device-key security primitives."""

import base64
from datetime import UTC, datetime, timedelta
import hashlib
import hmac
import json
import secrets


class TokenError(ValueError):
    pass


def hash_password(password: str, *, iterations: int = 310_000) -> str:
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(digest).decode()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.urlsafe_b64decode(salt), int(rounds))
        return hmac.compare_digest(base64.urlsafe_b64encode(digest).decode(), expected)
    except (ValueError, TypeError):
        return False


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_access_token(user_id: int, role: str, secret: str, expires_minutes: int) -> str:
    now = datetime.now(UTC)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": str(user_id), "role": role, "iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=expires_minutes)).timestamp())}
    unsigned = f"{_b64(json.dumps(header, separators=(',', ':')).encode())}.{_b64(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(secret.encode(), unsigned.encode(), hashlib.sha256).digest()
    return f"{unsigned}.{_b64(signature)}"


def decode_access_token(token: str, secret: str) -> dict:
    try:
        header_raw, payload_raw, signature = token.split(".")
        unsigned = f"{header_raw}.{payload_raw}"
        expected = hmac.new(secret.encode(), unsigned.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _unb64(signature)):
            raise TokenError("Invalid token signature")
        header = json.loads(_unb64(header_raw))
        payload = json.loads(_unb64(payload_raw))
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise TokenError("Unsupported token header")
        if int(payload["exp"]) <= int(datetime.now(UTC).timestamp()):
            raise TokenError("Token has expired")
        int(payload["sub"])
        return payload
    except (ValueError, KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        if isinstance(exc, TokenError):
            raise
        raise TokenError("Invalid token") from exc


def generate_device_credential(device_uid: str) -> tuple[str, str]:
    secret = secrets.token_urlsafe(32)
    return f"{device_uid}.{secret}", secret


def hash_device_secret(secret: str, pepper: str) -> str:
    return hmac.new(pepper.encode(), secret.encode(), hashlib.sha256).hexdigest()


def verify_device_secret(secret: str, encoded: str, pepper: str) -> bool:
    return hmac.compare_digest(hash_device_secret(secret, pepper), encoded)
