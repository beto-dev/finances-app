from dataclasses import dataclass

from domain.entities.user import User

AVATAR_KINDS = ("emoji", "google")
MAX_NAME_LENGTH = 100
# An emoji with skin tone / ZWJ sequences (e.g. 👨‍👩‍👧) can take several code points.
MAX_EMOJI_LENGTH = 16


class ProfileError(ValueError):
    pass


@dataclass
class ProfileUpdate:
    full_name: str | None
    avatar_kind: str | None
    avatar_emoji: str | None


def validate_profile(
    full_name: str | None, avatar_kind: str | None, avatar_emoji: str | None, google_avatar_url: str | None
) -> ProfileUpdate:
    name = (full_name or "").strip() or None
    if name is not None and len(name) > MAX_NAME_LENGTH:
        raise ProfileError(f"El nombre no puede superar {MAX_NAME_LENGTH} caracteres")

    emoji = (avatar_emoji or "").strip() or None
    if emoji is not None and (len(emoji) > MAX_EMOJI_LENGTH or emoji.isalnum()):
        raise ProfileError("El avatar debe ser un emoji")

    if avatar_kind is not None and avatar_kind not in AVATAR_KINDS:
        raise ProfileError("Tipo de avatar inválido")
    if avatar_kind == "emoji" and emoji is None:
        raise ProfileError("Elige un emoji para el avatar")
    if avatar_kind == "google" and not google_avatar_url:
        raise ProfileError("Tu cuenta de Google no tiene foto de perfil")

    return ProfileUpdate(full_name=name, avatar_kind=avatar_kind, avatar_emoji=emoji)


def avatar_url(user: User) -> str | None:
    """The photo members should see, only when the user picked their Google photo."""
    return user.google_avatar_url if user.avatar_kind == "google" else None


def google_avatar_from_jwt(payload: dict) -> str | None:
    metadata = payload.get("user_metadata")
    if not isinstance(metadata, dict):
        return None
    url = metadata.get("avatar_url") or metadata.get("picture")
    return url if isinstance(url, str) and url.startswith("https://") else None
