from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.auth import RegisterRequest, LoginRequest
from app.services.auth_service import register_user, login_user
from app.api.deps import get_db

router = APIRouter(prefix="/auth")

@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    return register_user(db, data.email, data.password)


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    token = login_user(db, data.email, data.password)

    if not token:
        raise HTTPException(status_code=400, detail="Invalid credentials")

    return {"access_token": token}

@router.get("/home")
def home():
    return {"access_token": "KARO ACCESS"}