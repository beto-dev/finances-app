from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.user import User
from domain.repositories.user_repository import UserRepository
from infrastructure.database.models import UserModel


def _to_entity(m: UserModel) -> User:
    return User(
        id=m.id,
        email=m.email,
        family_id=m.family_id,
        created_at=m.created_at,
        updated_at=m.updated_at,
        hashed_password=m.hashed_password,
        full_name=m.full_name,
        supabase_user_id=m.supabase_user_id,
        avatar_kind=m.avatar_kind,
        avatar_emoji=m.avatar_emoji,
        google_avatar_url=m.google_avatar_url,
    )


class SQLUserRepository(UserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        m = result.scalar_one_or_none()
        return _to_entity(m) if m else None

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(UserModel).where(UserModel.email == email))
        m = result.scalar_one_or_none()
        return _to_entity(m) if m else None

    async def get_by_supabase_user_id(self, supabase_user_id: UUID) -> User | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.supabase_user_id == supabase_user_id)
        )
        m = result.scalar_one_or_none()
        return _to_entity(m) if m else None

    async def create(self, email: str, hashed_password: str | None, family_id: UUID | None) -> User:
        m = UserModel(email=email, hashed_password=hashed_password, family_id=family_id)
        self._session.add(m)
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def create_from_supabase(self, email: str, supabase_user_id: UUID, full_name: str | None) -> User:
        m = UserModel(email=email, supabase_user_id=supabase_user_id, full_name=full_name)
        self._session.add(m)
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def link_supabase_user_id(self, user_id: UUID, supabase_user_id: UUID) -> User:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        m = result.scalar_one()
        m.supabase_user_id = supabase_user_id
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def update_family(self, user_id: UUID, family_id: UUID) -> User:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        m = result.scalar_one()
        m.family_id = family_id
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def update_name(self, user_id: UUID, full_name: str | None) -> User:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        m = result.scalar_one()
        m.full_name = full_name
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def update_profile(
        self, user_id: UUID, full_name: str | None, avatar_kind: str | None, avatar_emoji: str | None
    ) -> User:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        m = result.scalar_one()
        m.full_name = full_name
        m.avatar_kind = avatar_kind
        m.avatar_emoji = avatar_emoji
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def update_google_avatar(self, user_id: UUID, google_avatar_url: str | None) -> User:
        result = await self._session.execute(select(UserModel).where(UserModel.id == user_id))
        m = result.scalar_one()
        m.google_avatar_url = google_avatar_url
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)
