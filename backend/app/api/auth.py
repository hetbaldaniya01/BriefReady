import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import current_user
from ..models import PasswordReset, User, utcnow
from ..schemas import ForgotIn, LoginIn, RegisterIn, ResetIn
from ..security import create_access_token, hash_password, hash_reset_token, verify_password
from ..serializers import user_out

router = APIRouter(tags=["auth"])


def _token_response(user: User) -> dict:
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": user_out(user)}


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "An account with this email already exists.")
    user = User(name=body.name.strip(), email=email, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_response(user)


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect.")
    return _token_response(user)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.post("/logout")
def logout():
    # Tokens are stateless; the client discards its token.
    return {"ok": True}


@router.post("/forgot-password")
def forgot_password(body: ForgotIn, db: Session = Depends(get_db)):
    response = {"message": "If an account exists for that email, a reset link has been created."}
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if user is not None:
        token = secrets.token_urlsafe(32)
        db.add(PasswordReset(
            user_id=user.id,
            token_hash=hash_reset_token(token),
            expires_at=utcnow() + timedelta(minutes=30),
        ))
        db.commit()
        if settings.app_env == "development":
            # No email service is configured in development, so the link is shown on screen.
            response["dev_reset_token"] = token
    return response


@router.post("/reset-password")
def reset_password(body: ResetIn, db: Session = Depends(get_db)):
    record = db.query(PasswordReset).filter(
        PasswordReset.token_hash == hash_reset_token(body.token),
        PasswordReset.used.is_(False),
    ).first()
    if record is None or record.expires_at < utcnow():
        raise HTTPException(400, "This reset link is invalid or has expired.")
    user = db.get(User, record.user_id)
    user.password_hash = hash_password(body.password)
    record.used = True
    db.commit()
    return {"message": "Password updated. You can log in now."}
