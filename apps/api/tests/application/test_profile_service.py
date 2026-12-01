"""Tests for validating a user's display name + avatar choice."""
from __future__ import annotations

import pytest

from application.services.profile_service import (
    ProfileError,
    avatar_url,
    google_avatar_from_jwt,
    validate_profile,
)
from tests.conftest import make_user

PHOTO = "https://lh3.googleusercontent.com/a/photo"


class TestValidateProfile:
    def test_trims_name_and_keeps_emoji(self) -> None:
        update = validate_profile("  Ana Pérez ", "emoji", " 🦊 ", None)
        assert (update.full_name, update.avatar_kind, update.avatar_emoji) == ("Ana Pérez", "emoji", "🦊")

    def test_blank_name_clears_it(self) -> None:
        assert validate_profile("   ", None, None, None).full_name is None

    def test_accepts_multi_codepoint_emoji(self) -> None:
        assert validate_profile(None, "emoji", "👨‍👩‍👧", None).avatar_emoji == "👨‍👩‍👧"

    def test_rejects_too_long_name(self) -> None:
        with pytest.raises(ProfileError):
            validate_profile("x" * 101, None, None, None)

    def test_rejects_plain_text_as_emoji(self) -> None:
        with pytest.raises(ProfileError):
            validate_profile(None, "emoji", "abc", None)

    def test_emoji_kind_requires_an_emoji(self) -> None:
        with pytest.raises(ProfileError):
            validate_profile(None, "emoji", None, None)

    def test_google_kind_requires_a_google_photo(self) -> None:
        with pytest.raises(ProfileError):
            validate_profile(None, "google", None, None)
        assert validate_profile(None, "google", None, PHOTO).avatar_kind == "google"

    def test_rejects_unknown_kind(self) -> None:
        with pytest.raises(ProfileError):
            validate_profile(None, "upload", None, None)


class TestAvatarUrl:
    def test_only_exposed_when_google_is_selected(self) -> None:
        user = make_user()
        user.google_avatar_url = PHOTO
        assert avatar_url(user) is None
        user.avatar_kind = "google"
        assert avatar_url(user) == PHOTO


class TestGoogleAvatarFromJwt:
    def test_reads_avatar_url_or_picture(self) -> None:
        assert google_avatar_from_jwt({"user_metadata": {"avatar_url": PHOTO}}) == PHOTO
        assert google_avatar_from_jwt({"user_metadata": {"picture": PHOTO}}) == PHOTO

    def test_ignores_missing_or_non_https(self) -> None:
        assert google_avatar_from_jwt({}) is None
        assert google_avatar_from_jwt({"user_metadata": {"avatar_url": "http://x"}}) is None
