from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories import UserRepository


async def get_current_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    x_clerk_id: str | None = Header(default=None, alias="X-Clerk-Id"),
    db: AsyncSession = Depends(get_db),
) -> UUID:
    """
    Auth dependency. In production, validate Clerk JWT.
    For development, accept X-User-Id or X-Clerk-Id headers.
    """
    user_repo = UserRepository(db)

    if x_user_id:
        try:
            user = await user_repo.get_by_id(UUID(x_user_id))
            if user:
                return user.id
        except ValueError:
            pass

    if x_clerk_id:
        user = await user_repo.get_by_clerk_id(x_clerk_id)
        if user:
            return user.id

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Provide X-User-Id or X-Clerk-Id header.",
    )
