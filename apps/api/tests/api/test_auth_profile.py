"""Tests for GET/PATCH /api/auth/me (display name + avatar)."""
from __future__ import annotations

from httpx import ASGITransport, AsyncClient

from infrastructure.auth.supabase_middleware import get_current_user_id
from presentation.dependencies import get_user_repo
from presentation.main import app
from tests.conftest import TEST_USER_ID, MockUserRepo, make_token, make_user


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token()}"}


def _client(repo: MockUserRepo) -> AsyncClient:
    app.dependency_overrides[get_current_user_id] = lambda: TEST_USER_ID
    app.dependency_overrides[get_user_repo] = lambda: repo
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


class TestProfile:
    async def test_get_me_returns_profile_fields(self) -> None:
        user = make_user()
        user.full_name = "Ana Pérez"
        async with _client(MockUserRepo(user)) as c:
            resp = await c.get("/api/auth/me", headers=auth_headers())
        app.dependency_overrides.clear()

        assert resp.status_code == 200
        body = resp.json()
        assert body["full_name"] == "Ana Pérez"
        assert body["avatar_kind"] is None
        assert body["avatar_url"] is None

    async def test_patch_me_updates_name_and_emoji(self) -> None:
        repo = MockUserRepo(make_user())
        async with _client(repo) as c:
            resp = await c.patch(
                "/api/auth/me",
                headers=auth_headers(),
                json={"full_name": " Ana ", "avatar_kind": "emoji", "avatar_emoji": "🦊"},
            )
        app.dependency_overrides.clear()

        assert resp.status_code == 200
        assert resp.json()["full_name"] == "Ana"
        assert resp.json()["avatar_emoji"] == "🦊"

    async def test_patch_me_rejects_google_without_photo(self) -> None:
        async with _client(MockUserRepo(make_user())) as c:
            resp = await c.patch("/api/auth/me", headers=auth_headers(), json={"avatar_kind": "google"})
        app.dependency_overrides.clear()

        assert resp.status_code == 400
