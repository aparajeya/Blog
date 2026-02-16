from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.auth import RegisterRequest, LoginRequest
from app.services.auth_service import register_user, login_user
from app.api.deps import get_db, get_current_user
from app.core.security import create_access_token


router = APIRouter(prefix="/home", dependencies=[Depends(get_current_user)])  # 🔐 APPLIES TO ALL ROUTES))


@router.get("/")
def home(curr_user = Depends(get_current_user)):
    try:
        print("API CALLED")
        print("AEEEEE", curr_user)
        print(curr_user.email) 
        at = create_access_token({"sub": curr_user.email})
        print(at)
        return {"access_token": f"KARO ACCESS with {at}"}
    except Exception as e:
        return {"access_token" : f"Exception Occurred {e}"}