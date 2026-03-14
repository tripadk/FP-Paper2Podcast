from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.schemas import UserProfileResponse, UserProfileUpdateRequest
from app.services.profile_service import get_or_create_profile, update_profile

router = APIRouter(prefix="/api/v1/user", tags=["user"])


@router.get("/profile", response_model=UserProfileResponse)
async def get_profile(
    user_email: str = Query(...),
    name: str = Query(default=""),
    profile_image: str = Query(default=""),
) -> UserProfileResponse:
    try:
        profile = get_or_create_profile(user_email=user_email, name=name, profile_image=profile_image)
        return UserProfileResponse(**profile)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/profile/update", response_model=UserProfileResponse)
async def post_profile_update(payload: UserProfileUpdateRequest) -> UserProfileResponse:
    try:
        profile = update_profile(
            user_email=payload.user_email,
            name=payload.name,
            institution=payload.institution,
            bio=payload.bio,
            profile_image=payload.profile_image,
        )
        return UserProfileResponse(**profile)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
