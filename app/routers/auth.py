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


def request_has_access(request: Request, db: Session) -> bool:
    user_id = read_auth_token(request.cookies.get(AUTH_COOKIE_NAME))
    if user_id and db.query(User).filter(User.id == user_id).first():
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
        max_age=settings.auth_cookie_max_age,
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
    response.delete_cookie(AUTH_COOKIE_NAME, path="/")
    response.delete_cookie(DEMO_COOKIE_NAME, path="/")
    return response
