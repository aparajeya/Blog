from fastapi import Depends, HTTPException, status
from jose import jwt
from sqlalchemy.orm import Session
from app.db.session import AsyncSessionLocal
from app.db.models import User
from app.core.security import SECRET_KEY, ALGORITHM
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# The yield is directly responsible for giving the same db object to all dependencies within a single request, and for cleaning it up afterward.
# So everytime you are calling get_db then for a single request it is always giving you the same object and not creating new connections or connection objects.
# Also we have written a finally which ensures that once a request life cycle is done then it can close the db object and thus close connections
# yield is exactly what ensures that a single request gets one shared db session and that it is safely closed afterward.
# def get_db():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()
# Commented the above logic out because we wanted functions/API's to be async. Now if we use sync db calls within async functions
# It would freeze the whole event loop and performance would plummet


# We might need to use websockets later for which async is much more suited
# What makes WebSockets suitable for async (3 core reasons)
# Reason 1 — Long-lived connections
# A WebSocket can stay open for hours.
# Async lets one server process manage thousands of these efficiently.
# Reason 2 — Event-driven
# You don’t control when messages arrive.
# You react to events → async is built for this.
# Reason 3 — Mostly I/O, little CPU
# Most of the time you are:
# waiting → waiting → waiting → message arrives → quick processing
# In the below example since we are using "with" Read About context managers in notes.txt
async def get_db():
    async with AsyncSessionLocal() as db:
        yield db


# What Depends means in plain English
# Depends(...) means:
# “FastAPI, please run this function for me first and give me its result.”
# It is FastAPI’s Dependency Injection system.
# What OAuth2PasswordBearer actually does
# This creates a dependency that reads the Bearer token from the request header.
# So when a client sends:
# Authorization: Bearer eyJhbGciOiJIUzI1Ni...
# oauth2_scheme() will return:
# "eyJhbGciOiJIUzI1Ni..."
# Then FastAPI injects it into your function:
# def get_current_user(token="eyJhbGciOiJIUzI1Ni..."):
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        role = payload.get("role")

        user = db.query(User).filter(User.email == email).first()
        if user is None:
            raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
        print("USER FOUND", user)
        user.role = role
        return user

    except:
        raise HTTPException(status_code=401)

def get_current_active_user(
    current_user = Depends(get_current_user)
):
    return current_user