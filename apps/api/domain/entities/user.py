from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass
class User:
    id: UUID
    email: str
    family_id: UUID | None
    created_at: datetime
    updated_at: datetime
    hashed_password: str | None = field(default=None, repr=False)
    full_name: str | None = None
    supabase_user_id: UUID | None = None
    # What members see next to the name: "emoji" (avatar_emoji), "google" (google_avatar_url) or None (initials)
    avatar_kind: str | None = None
    avatar_emoji: str | None = None
    google_avatar_url: str | None = None
