"""Authentication, guest onboarding, and bearer token resolution service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import generate_bearer_token, hash_password, hash_token, verify_password
from app.db.models import AuthTokenModel, UserModel
from app.schemas.auth import (
    AuthTokenResponse,
    GuestAuthRequest,
    LoginRequest,
    RegisterRequest,
    UserProfile,
)


def _to_profile(user: UserModel) -> UserProfile:
    return UserProfile(
        user_id=user.id,
        username=user.username,
        email=user.email,
        display_name=user.display_name,
        is_guest=user.is_guest,
        preferred_language=user.preferred_language,
        learner_level=user.learner_level,
        created_at=user.created_at,
    )


class AuthService:
    """Manages user registration, login, guest tokens, and token verification."""

    def __init__(self, *, token_ttl_hours: int = 168) -> None:
        self._ttl_hours = token_ttl_hours

    def register(self, db: Session, req: RegisterRequest) -> AuthTokenResponse:
        existing = db.scalar(
            select(UserModel).where(
                or_(
                    UserModel.username == req.username,
                    UserModel.email == req.email if req.email else False,
                )
            )
        )
        if existing is not None:
            raise ConflictError("Username or email is already registered.", code="USER_ALREADY_EXISTS")

        user = UserModel(
            id=f"usr_{uuid.uuid4().hex[:12]}",
            username=req.username,
            email=req.email,
            password_hash=hash_password(req.password),
            display_name=req.display_name or req.username,
            is_guest=False,
            preferred_language=req.preferred_language,
            learner_level=req.learner_level,
        )
        db.add(user)
        db.flush()
        token_resp = self._issue_token(db, user)
        db.commit()
        return token_resp

    def login(self, db: Session, req: LoginRequest) -> AuthTokenResponse:
        user = db.scalar(
            select(UserModel).where(
                or_(UserModel.username == req.username, UserModel.email == req.username)
            )
        )
        if user is None or not user.password_hash or not verify_password(req.password, user.password_hash):
            raise UnauthorizedError("Invalid username/email or password.")
        token_resp = self._issue_token(db, user)
        db.commit()
        return token_resp

    def create_guest(self, db: Session, req: GuestAuthRequest) -> AuthTokenResponse:
        user = UserModel(
            id=f"usr_{uuid.uuid4().hex[:12]}",
            username=None,
            email=None,
            password_hash=None,
            display_name=req.display_name,
            is_guest=True,
            preferred_language=req.preferred_language,
            learner_level=req.learner_level,
        )
        db.add(user)
        db.flush()
        token_resp = self._issue_token(db, user)
        db.commit()
        return token_resp

    def resolve_user(self, db: Session, raw_token: str) -> UserModel:
        if not raw_token:
            raise UnauthorizedError("Missing bearer token.")
        token_row = db.scalar(
            select(AuthTokenModel).where(
                AuthTokenModel.token_hash == hash_token(raw_token),
                AuthTokenModel.revoked.is_(False),
            )
        )
        if token_row is None:
            raise UnauthorizedError("Invalid or revoked access token.")
        expires_at = token_row.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at < datetime.now(UTC):
            raise UnauthorizedError("Access token has expired.")
        user = db.get(UserModel, token_row.user_id)
        if user is None:
            raise UnauthorizedError("Token user does not exist.")
        return user

    def to_profile(self, user: UserModel) -> UserProfile:
        return _to_profile(user)

    def _issue_token(self, db: Session, user: UserModel) -> AuthTokenResponse:
        raw_token = generate_bearer_token()
        expires_at = datetime.now(UTC) + timedelta(hours=self._ttl_hours)
        db.add(
            AuthTokenModel(
                id=f"tok_{uuid.uuid4().hex[:12]}",
                token_hash=hash_token(raw_token),
                user_id=user.id,
                expires_at=expires_at,
                revoked=False,
            )
        )
        return AuthTokenResponse(
            access_token=raw_token,
            token_type="bearer",
            expires_at=expires_at,
            user=_to_profile(user),
        )
