"""Password, token, and server-side scope checks."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Floor, Meter, Unit, User

passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return passwords.hash(password)


def verify_password(password: str, saved_hash: str) -> bool:
    return passwords.verify(password, saved_hash)


def jwt_secret() -> str:
    secret = os.environ.get("JWT_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError("Set a random JWT_SECRET of at least 32 characters")
    return secret


def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=30),
            "iss": "sparkwatch",
            "aud": "sparkwatch-api",
        },
        jwt_secret(),
        algorithm=ALGORITHM,
    )


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(get_session),
) -> User:
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        payload = jwt.decode(
            credentials.credentials,
            jwt_secret(),
            algorithms=[ALGORITHM],
            audience="sparkwatch-api",
            issuer="sparkwatch",
            options={"require": ["sub", "iat", "exp"]},
        )
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError, KeyError) as exc:
        raise unauthorized from exc
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


def visible_building_id(session: Session, user: User) -> int | None:
    """Return one permitted building; None means an admin may see all."""
    if user.role == "admin":
        return None
    if user.role == "manager" and user.building_id is not None:
        return user.building_id
    if user.role == "resident" and user.unit_id is not None:
        building_id = session.scalar(
            select(Floor.building_id)
            .join(Unit, Unit.floor_id == Floor.id)
            .where(Unit.id == user.unit_id)
        )
        if building_id is not None:
            return building_id
    raise HTTPException(status_code=403, detail="No building assigned to this account")


def require_building(session: Session, user: User, building_id: int) -> None:
    visible = visible_building_id(session, user)
    if visible is not None and visible != building_id:
        raise HTTPException(status_code=403, detail="Building access denied")


def resolve_scope(
    session: Session, user: User, requested_building_id: int | None
) -> tuple[int | None, int | None]:
    """Return permitted building and unit filters for a read request."""
    visible = visible_building_id(session, user)
    if requested_building_id is not None and visible is not None:
        if requested_building_id != visible:
            raise HTTPException(status_code=403, detail="Building access denied")
    building_id = requested_building_id if requested_building_id is not None else visible
    unit_id = user.unit_id if user.role == "resident" else None
    return building_id, unit_id


def require_meter(session: Session, user: User, meter_id: int) -> None:
    scope = session.execute(
        select(Meter.unit_id, Meter.assigned_user_id, Floor.building_id)
        .join(Unit, Meter.unit_id == Unit.id)
        .join(Floor, Unit.floor_id == Floor.id)
        .where(Meter.id == meter_id)
    ).one_or_none()
    if scope is None:
        raise HTTPException(status_code=404, detail="Meter not found")
    unit_id, assigned_user_id, building_id = scope
    require_building(session, user, building_id)
    if user.role == "resident" and (
        user.unit_id != unit_id or assigned_user_id not in (None, user.id)
    ):
        raise HTTPException(status_code=403, detail="Meter access denied")
