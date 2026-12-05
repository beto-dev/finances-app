from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities.user import User


class UserRepository(ABC):
    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def get_by_supabase_user_id(self, supabase_user_id: UUID) -> User | None: ...

    @abstractmethod
    async def create(self, email: str, hashed_password: str | None, family_id: UUID | None) -> User: ...

    @abstractmethod
    async def create_from_supabase(
        self, email: str, supabase_user_id: UUID, full_name: str | None
    ) -> User: ...

    @abstractmethod
    async def link_supabase_user_id(self, user_id: UUID, supabase_user_id: UUID) -> User: ...

    @abstractmethod
    async def update_family(self, user_id: UUID, family_id: UUID) -> User: ...

    @abstractmethod
    async def update_name(self, user_id: UUID, full_name: str | None) -> User: ...

    @abstractmethod
    async def update_profile(
        self, user_id: UUID, full_name: str | None, avatar_kind: str | None, avatar_emoji: str | None
    ) -> User: ...

    @abstractmethod
    async def update_google_avatar(self, user_id: UUID, google_avatar_url: str | None) -> User: ...
