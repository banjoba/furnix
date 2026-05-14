from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings

settings = get_settings()

_bearer = HTTPBearer()


class Principal:
    def __init__(self, tenant_id: str, user_id: str, role: str) -> None:
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.role = role

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


def create_token(tenant_id: str, user_id: str, role: str = "member") -> str:
    payload = {
        "sub": user_id,
        "tenant": tenant_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _decode(token: str) -> Principal:
    try:
        data = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return Principal(tenant_id=data["tenant"], user_id=data["sub"], role=data.get("role", "member"))
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


def get_principal(creds: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)]) -> Principal:
    return _decode(creds.credentials)


CurrentUser = Annotated[Principal, Depends(get_principal)]
