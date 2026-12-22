"""Authentication and authorization dependencies."""

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Device, User
from .security import TokenError, decode_access_token, verify_device_secret

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_current_user(request: Request, token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_access_token(token, request.app.state.settings.jwt_secret)
    except TokenError:
        raise unauthorized
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise unauthorized
    return user


def require_roles(*roles: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return user
    return dependency


def get_current_device(
    request: Request,
    x_api_key: str = Header(..., alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> Device:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid device API key")
    try:
        uid, secret = x_api_key.split(".", 1)
    except ValueError:
        raise unauthorized
    device = db.scalar(select(Device).where(Device.device_uid == uid))
    if not device or not device.is_active or not verify_device_secret(secret, device.api_key_hash, request.app.state.settings.api_key_pepper):
        raise unauthorized
    return device
