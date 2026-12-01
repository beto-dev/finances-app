from fastapi import APIRouter, Depends, HTTPException

from application.services.profile_service import ProfileError, avatar_url, validate_profile
from domain.entities.user import User
from infrastructure.repositories.sql_user_repository import SQLUserRepository
from presentation.dependencies import CurrentUserId, get_user_repo
from presentation.schemas.user import ProfileResponse, ProfileUpdateRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _to_profile(user: User) -> ProfileResponse:
    return ProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        avatar_kind=user.avatar_kind,
        avatar_emoji=user.avatar_emoji,
        avatar_url=avatar_url(user),
        google_avatar_url=user.google_avatar_url,
    )


@router.get("/me", response_model=ProfileResponse)
async def get_me(current_user_id: CurrentUserId, user_repo: SQLUserRepository = Depends(get_user_repo)):
    user = await user_repo.get_by_id(current_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return _to_profile(user)


@router.patch("/me", response_model=ProfileResponse)
async def update_me(
    body: ProfileUpdateRequest,
    current_user_id: CurrentUserId,
    user_repo: SQLUserRepository = Depends(get_user_repo),
):
    user = await user_repo.get_by_id(current_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    try:
        update = validate_profile(body.full_name, body.avatar_kind, body.avatar_emoji, user.google_avatar_url)
    except ProfileError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    user = await user_repo.update_profile(current_user_id, update.full_name, update.avatar_kind, update.avatar_emoji)
    return _to_profile(user)
