from app.services.auth_service import (
    create_auth_token,
    create_demo_token,
    hash_password,
    read_auth_token,
    read_demo_token,
    verify_password,
)


def test_password_hash_rejects_wrong_password():
    stored_hash = hash_password("correct-password")
    assert verify_password("correct-password", stored_hash)
    assert not verify_password("wrong-password", stored_hash)


def test_auth_and_demo_tokens_are_valid():
    auth_token = create_auth_token("user-123")
    demo_token = create_demo_token()
    assert read_auth_token(auth_token) == "user-123"
    assert read_demo_token(demo_token)


def test_tampered_tokens_are_rejected():
    auth_token = create_auth_token("user-123")
    demo_token = create_demo_token()
    assert read_auth_token(auth_token + "tampered") is None
    assert not read_demo_token(demo_token + "tampered")


def test_signup_and_login_require_the_correct_password():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    signup_response = signup(
        SignupRequest(
            name="HR Demo",
            email="hr@example.com",
            password="strong-password",
            confirm_password="strong-password",
        ),
        db,
    )
    assert signup_response.status_code == 201
    assert db.query(User).filter(User.email == "hr@example.com").one()

    try:
        login(LoginRequest(email="hr@example.com", password="wrong-password"), db)
        assert False, "Expected incorrect password to be rejected"
    except HTTPException as exc:
        assert exc.status_code == 401

    login_response = login(
        LoginRequest(email="hr@example.com", password="strong-password"),
        db,
    )
    assert login_response.status_code == 200
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models.user import User
from app.routers.auth import login, signup
from app.schemas.auth import LoginRequest, SignupRequest
