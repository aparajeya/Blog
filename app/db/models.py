from sqlalchemy import Column, Integer, String
from .session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String, nullable=True)
    auth_provider = Column(String, default="local")
    role = Column(String, default="user")
    provider_id = Column(String, nullable=True)
