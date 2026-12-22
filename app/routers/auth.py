import secrets
from urllib.parse import urlencode
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from sqlalchemy.orm import Session
from uuid import uuid4
from app.config import FRONTEND_DIR, settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest, SignupRequest
from app.services.auth_service import (
    AUTH_COOKIE_NAME,
    DEMO_COOKIE_NAME,
    create_auth_token,
    create_demo_token,
    hash_password,
    read_auth_token,
    read_demo_token,
    verify_password,
)


router = APIRouter()
GOOGLE_STATE_COOKIE = "ai_oauth_state"


def request_has_access(request: Request, db: Session) -> bool:
    if read_auth_token(request.cookies.get(AUTH_COOKIE_NAME)):
        return True
    return read_demo_token(request.cookies.get(DEMO_COOKIE_NAME))


def require_access(request: Request, db: Session = Depends(get_db)) -> None:
    if not request_has_access(request, db):
        raise HTTPException(status_code=401, detail="Authentication required.")


def set_auth_cookie(response: JSONResponse, token: str) -> None:
    response.set_cookie(
        AUTH_COOKIE_NAME,
        token,
        max_age=settings.auth_cookie_max_age,
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
        path="/",
    )


@router.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    if request_has_access(request, db):
        return RedirectResponse("/app", status_code=303)
    return FileResponse(FRONTEND_DIR / "login.html")


@router.get("/signup")
def signup_page(request: Request, db: Session = Depends(get_db)):
    if request_has_access(request, db):
        return RedirectResponse("/app", status_code=303)
    return FileResponse(FRONTEND_DIR / "signup.html")


@router.get("/demo")
def demo(request: Request):
    response = RedirectResponse("/app", status_code=303)
    response.set_cookie(
        DEMO_COOKIE_NAME,
        create_demo_token(),
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
        path="/",
    )
    return response


@router.post("/api/auth/signup", response_model=AuthResponse)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == request.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        id=str(uuid4()),
        name=request.name.strip(),
        email=request.email,
        password_hash=hash_password(request.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    response = JSONResponse(
        {"status": "created", "name": user.name, "email": user.email},
        status_code=201,
    )
    set_auth_cookie(response, create_auth_token(user.id))
    return response


@router.post("/api/auth/login", response_model=AuthResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email).first()
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    response = JSONResponse(
        {"status": "authenticated", "name": user.name, "email": user.email},
    )
    set_auth_cookie(response, create_auth_token(user.id))
    return response


@router.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(
        AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
    )
    response.delete_cookie(
        DEMO_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
    )
    response.delete_cookie("ai_demo", path="/")
    return response


def _google_redirect_uri(request: Request) -> str:
    url = str(request.url_for("google_callback"))
    if request.headers.get("x-forwarded-proto") == "https" and url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    return url


@router.get("/api/auth/providers")
def auth_providers():
    return {
        "email": True,
        "google": bool(settings.google_client_id and settings.google_client_secret),
    }


@router.get("/api/auth/google/login")
def google_login(request: Request):
    if not settings.google_client_id or not settings.google_client_secret:
        return RedirectResponse("/login?error=google_not_configured", status_code=303)
    state = secrets.token_urlsafe(24)
    params = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": _google_redirect_uri(request),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
    )
    response = RedirectResponse(f"https://accounts.google.com/o/oauth2/v2/auth?{params}", status_code=303)
    response.set_cookie(
        GOOGLE_STATE_COOKIE,
        state,
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
        path="/",
    )
    return response


@router.get("/api/auth/google/callback", name="google_callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
):
    expected_state = request.cookies.get(GOOGLE_STATE_COOKIE)
    if (
        error
        or not code
        or not state
        or not expected_state
        or not secrets.compare_digest(state, expected_state)
        or not settings.google_client_id
        or not settings.google_client_secret
    ):
        return RedirectResponse("/login?error=google_failed", status_code=303)

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uri": _google_redirect_uri(request),
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                return RedirectResponse("/login?error=google_failed", status_code=303)
            access_token = token_resp.json().get("access_token")
            if not access_token:
                return RedirectResponse("/login?error=google_failed", status_code=303)
            user_resp = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if user_resp.status_code != 200:
                return RedirectResponse("/login?error=google_failed", status_code=303)
            profile = user_resp.json()
    except httpx.HTTPError:
        return RedirectResponse("/login?error=google_failed", status_code=303)

    email = (profile.get("email") or "").strip().lower()
    if not email:
        return RedirectResponse("/login?error=google_failed", status_code=303)
    name = (profile.get("name") or email.split("@", 1)[0]).strip() or "User"

    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            id=str(uuid4()),
            name=name[:100],
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    response = RedirectResponse("/app", status_code=303)
    response.delete_cookie(GOOGLE_STATE_COOKIE, path="/")
    response.set_cookie(
        AUTH_COOKIE_NAME,
        create_auth_token(user.id),
        max_age=settings.auth_cookie_max_age,
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
        path="/",
    )
    return response
