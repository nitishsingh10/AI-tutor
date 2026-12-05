"""Authentication and learner profile public schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str | None = Field(default=None, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=120)
    preferred_language: Literal["python", "javascript", "cpp", "java"] = "python"
    learner_level: Literal["beginner", "intermediate", "advanced"] = "beginner"


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class GuestAuthRequest(BaseModel):
    display_name: str = Field(default="Guest Learner", max_length=120)
    preferred_language: Literal["python", "javascript", "cpp", "java"] = "python"
    learner_level: Literal["beginner", "intermediate", "advanced"] = "beginner"


class UserProfile(BaseModel):
    user_id: str
    username: str | None = None
    email: str | None = None
    display_name: str
    is_guest: bool
    preferred_language: str
    learner_level: str
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserProfile
