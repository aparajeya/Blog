from fastapi import APIRouter, Depends, Request ,HTTPException
from sqlalchemy.orm import Session
from app.schemas.auth import RegisterRequest, LoginRequest
from app.services.auth_service import register_user, login_user
from app.services.user_service import get_user_by_email, create_google_user
from app.api.deps import get_db
from authlib.integrations.starlette_client import OAuth
from fastapi.responses import JSONResponse, RedirectResponse
import os
import urllib
import secrets
import requests
from app.core.security import create_access_token

router = APIRouter(prefix="/auth")

# ---------------- GOOGLE OAUTH SETUP ---------------- #

oauth = OAuth()

oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)

# ---------------- NORMAL AUTH ---------------- #
@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    return register_user(db, data.email, data.password)


@router.post("/login")
async def login(data: LoginRequest, db: Session = Depends(get_db)):
    token = await login_user(db, data.email, data.password)

    if not token:
        raise HTTPException(status_code=400, detail="Invalid credentials")

    return {"access_token": token}


# ---------------- GOOGLE AUTH ---------------- # 
#
# NOTE: AUTHLIB IMPLEMENTATION HAS BEEN COMMENTED OUT BY ME TO BETTER UNDERSTAND OAUTH2 FLOW.
#
# @router.get("/google")
# async def google_login(request: Request):
#     redirect_uri = request.url_for("google_callback")
#     return await oauth.google.authorize_redirect(request, redirect_uri)

@router.get("/google")
async def google_login(request: Request):
    """
    STEP 1:
    Frontend calls this endpoint when user clicks "Login with Google"

    This endpoint:
    - Generates CSRF-safe `state`
    - Redirects user to Google login + consent screen
    """
    # 🔐 CSRF protection value
    state = secrets.token_urlsafe(16)

    # Google OAuth parameters
    params = {
        "client_id": os.getenv("GOOGLE_CLIENT_ID"),
        "redirect_uri": os.getenv("GOOGLE_REDIRECT_URI"),
        "response_type": "code",           # OAuth authorization code flow
        "scope": "openid email profile",   # Required scopes
        "state": state,                    # CSRF protection
        "access_type": "offline",          # Needed for refresh token
        "prompt": "consent",               # Force consent screen
    }

    # Construct Google login URL
    #google_login_url = f"{os.getenv("GOOGLE_AUTH_URL")}?{urllib.parse.urlencode(params)}"


    google_auth_url = os.getenv("GOOGLE_AUTH_URL")

    google_login_url = (
        f"{google_auth_url}?"
        f"{urllib.parse.urlencode(params)}"
    )


    # 3️⃣ Redirect response
    response = RedirectResponse(url=google_login_url)

    # 4️⃣ Store state in HttpOnly cookie
    response.set_cookie(
        key="oauth_state",
        value=state,
        httponly=True,      # 🔐 JS cannot read
        secure=True,        # 🔐 HTTPS only
        samesite="lax",     # 🔐 OAuth-safe
        max_age=300         # 5 minutes
    )

    return response


@router.get("/google/callback")
async def google_callback(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    STEP 2:
    Google redirects user back here with:
    - ?code=...
    - ?state=...

    This endpoint:
    - Validates CSRF state
    - Exchanges code → Google tokens
    - Fetches Google user profile
    - Creates or fetches user in DB
    - Issues YOUR JWT
    """

    # Extract query params
    code = request.query_params.get("code")
    state_from_query_params = request.query_params.get("state") #state from query params
    state_from_cookie = request.cookies.get("oauth_state") #state_from_cookie

    # ❌ Missing code = invalid OAuth response
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")

    # 🔐 CSRF check
    if state_from_cookie != state_from_query_params:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    # Exchange authorization code for access token + id_token
    token_response = requests.post(
        os.getenv("GOOGLE_TOKEN_URL"),
        data={
            "client_id": os.getenv("GOOGLE_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": os.getenv("GOOGLE_REDIRECT_URI"),
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    if token_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to exchange code for token")

    token_data = token_response.json()

    access_token = token_data.get("access_token")
    id_token = token_data.get("id_token")  # JWT issued by Google

    if not access_token:
        raise HTTPException(status_code=400, detail="Missing access token from Google")

    # Fetch user profile using Google access token
    userinfo_response = requests.get(
        os.getenv("GOOGLE_USERINFO_URL"),
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    if userinfo_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to fetch user info")

    user_info = userinfo_response.json()


    # Ensure email exists and is verified
    if not user_info.get("email"):
        raise HTTPException(status_code=400, detail="Email not provided by Google")

    if not user_info.get("email_verified"):
        raise HTTPException(status_code=400, detail="Google email not verified")

    email = user_info["email"]
    google_id = user_info["sub"]  # Stable Google user ID


    # Fetch user from your DB
    user = await get_user_by_email(db, email)

    if not user:
        # First-time Google login → create user
        user = await create_google_user(
            db=db,
            email=email,
        )
    
    jwt_access_token = await create_access_token({"sub": user.email})#await create_access_token(subject=user.email)

    response = JSONResponse(
        content={
            "access_token": jwt_access_token,
            "token_type": "bearer"
        }
    )

    response.delete_cookie("oauth_state") # Deleting this is critical so as to prevent any replay attacks.

    return response

# @router.get("/google/callback", name="google_callback")
# async def google_callback(
#     request: Request,
#     db: Session = Depends(get_db)
# ):
#     token = await oauth.google.authorize_access_token(request)
#     user_info = token.get("userinfo")

#     if not user_info:
#         raise HTTPException(status_code=400, detail="Google authentication failed")

#     email = user_info["email"]

#     # 🔹 create or fetch user
#     user = get_user_by_email(db, email)

#     if not user:
#         # user = create_google_user(
#         #     db=db,
#         #     email=email,
#         #     name=user_info.get("name")
#         # )
#         user = create_google_user(
#             db=db,
#             email=email,
#         )

#     access_token = login_user(subject=user.email)

#     return {
#         "access_token": access_token,
#         "token_type": "bearer"
#     }
