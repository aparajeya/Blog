from sqlalchemy.orm import Session
from app.db.models import User
from app.core.security import hash_password, verify_password, create_access_token
from sqlalchemy import select


async def register_user(db: Session, email: str, password: str):
    user = User(
        email=email,
        hashed_password=hash_password(password),
        auth_provider="local"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


async def login_user(db: Session, email: str, password: str):
    #user = db.query(User).filter(User.email == email).first()
    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        return None

    if not user:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    token = await create_access_token({"sub": user.email}) # If you want to add more data in JWT add details here
    return token
