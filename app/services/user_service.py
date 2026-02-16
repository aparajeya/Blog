from app.db.models import User
from app.core.security import hash_password, verify_password, create_access_token
import os
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession




async def get_user_by_email(db: AsyncSession, email: str):
    stmt = select(User).where(
        User.email == email,
    )

    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    return user

async def create_google_user(db: AsyncSession, email: str):
    user = User(
        email=email,
        hashed_password=hash_password(
            os.getenv("PASSWORD_FOR_GOOGLE_USER")
        ),
        auth_provider="google",
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user
