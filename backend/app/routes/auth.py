"""Login, current user, and admin-managed demo accounts."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Building, Floor, Unit, User
from app.schemas import LoginRequest, TokenPublic, UserCreate, UserPublic
from app.security import create_token, current_user, hash_password, verify_password

router = APIRouter(prefix="/api/v1", tags=["auth"])


@router.get("/users", response_model=list[UserPublic])
def list_users(
    session: Session = Depends(get_session),
    actor: User = Depends(current_user),
):
    if actor.role == "admin":
        return session.scalars(select(User).order_by(User.id)).all()
    if actor.role == "manager" and actor.building_id is not None:
        return session.scalars(
            select(User)
            .join(Unit, User.unit_id == Unit.id)
            .join(Floor, Unit.floor_id == Floor.id)
            .where(User.role == "resident", Floor.building_id == actor.building_id)
            .order_by(User.id)
        ).all()
    raise HTTPException(status_code=403, detail="Manager or admin role required")


@router.post("/auth/login", response_model=TokenPublic)
def login(data: LoginRequest, session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(User.email == data.email.strip().lower()))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.get("/auth/me", response_model=UserPublic)
def me(user: User = Depends(current_user)):
    return user


@router.post("/users", response_model=UserPublic, status_code=201)
def create_user(
    data: UserCreate,
    session: Session = Depends(get_session),
    actor: User = Depends(current_user),
):
    if actor.role not in {"admin", "manager"}:
        raise HTTPException(status_code=403, detail="Manager or admin role required")
    if actor.role == "manager" and data.role != "resident":
        raise HTTPException(status_code=403, detail="Managers may only create residents")

    if data.role == "resident":
        unit = session.get(Unit, data.unit_id) if data.unit_id is not None else None
        if unit is None:
            raise HTTPException(status_code=422, detail="Resident requires a valid unit_id")
        if data.building_id is not None:
            raise HTTPException(status_code=422, detail="Resident must not set building_id")
        if actor.role == "manager":
            floor = session.get(Floor, unit.floor_id)
            if floor.building_id != actor.building_id:
                raise HTTPException(status_code=403, detail="Unit is outside your building")
    elif data.role == "manager":
        if data.building_id is None or session.get(Building, data.building_id) is None:
            raise HTTPException(status_code=422, detail="Manager requires a valid building_id")
        if data.unit_id is not None:
            raise HTTPException(status_code=422, detail="Manager must not set unit_id")
    elif data.unit_id is not None or data.building_id is not None:
        raise HTTPException(status_code=422, detail="Admin must not set unit_id or building_id")

    user = User(
        name=data.name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        role=data.role,
        unit_id=data.unit_id,
        building_id=data.building_id,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Email already exists") from exc
    session.refresh(user)
    return user
