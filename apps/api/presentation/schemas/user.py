from uuid import UUID

from pydantic import BaseModel, Field


class ProfileResponse(BaseModel):
    id: UUID
    email: str
    full_name: str | None
    avatar_kind: str | None
    avatar_emoji: str | None
    # The photo to show (only when avatar_kind == "google")
    avatar_url: str | None
    # The user's Google photo, whether or not it's selected — lets the profile form offer it
    google_avatar_url: str | None


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(None, max_length=255)
    avatar_kind: str | None = None
    avatar_emoji: str | None = Field(None, max_length=64)
