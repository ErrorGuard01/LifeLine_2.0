from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models.models import User
from backend.app.schemas.schemas import UserCreate, UserResponse, LoginRequest, TokenResponse
from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    require_authenticated,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

ALLOWED_SELF_REGISTER_ROLES = {"citizen", "volunteer"}


@router.post("/register", response_model=UserResponse)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email.strip().lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Prevent privilege escalation: public signup can never self-assign authority/admin/hospital/rescuer
    requested_role = (user_in.role or "citizen").strip().lower()
    safe_role = requested_role if requested_role in ALLOWED_SELF_REGISTER_ROLES else "citizen"

    new_user = User(
        email=user_in.email.strip().lower(),
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name.strip(),
        role=safe_role,
        phone=user_in.phone,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.post("/login", response_model=TokenResponse)
def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == login_data.email.strip().lower()).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token({"sub": user.email, "uid": user.id, "role": user.role, "name": user.full_name})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def get_current_user(
    claims: Dict[str, Any] = Depends(require_authenticated),
    db: Session = Depends(get_db),
):
    email = claims.get("sub")
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Authenticated user not found")
    return user
