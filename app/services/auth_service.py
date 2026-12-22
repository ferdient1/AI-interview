import base64
import hashlib
import hmac
import secrets
import time
from app.config import settings


PBKDF2_ITERATIONS = 250_000
AUTH_COOKIE_NAME = "ai_auth"
DEMO_COOKIE_NAME = "ai_demo_v2"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        base64.urlsafe_b64encode(salt).decode("ascii").rstrip("="),
        base64.urlsafe_b64encode(digest).decode("ascii").rstrip("="),
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, digest_text = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        salt = base64.urlsafe_b64decode(salt_text + "=" * (-len(salt_text) % 4))
        expected = base64.urlsafe_b64decode(digest_text + "=" * (-len(digest_text) % 4))
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _sign(payload: str) -> str:
    signature = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}.{signature}"


def _verify_signed_token(token: str) -> str | None:
    try:
        payload, signature = token.rsplit(".", 1)
        expected = hmac.new(
            settings.auth_secret_key.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        return payload
    except (AttributeError, ValueError):
        return None


def create_auth_token(user_id: str) -> str:
    expires = int(time.time()) + settings.auth_cookie_max_age
    return _sign(f"{user_id}.{expires}")


def read_auth_token(token: str | None) -> str | None:
    payload = _verify_signed_token(token) if token else None
    if not payload:
        return None
    try:
        user_id, expires_text = payload.rsplit(".", 1)
        if int(expires_text) < int(time.time()):
            return None
        return user_id
    except (ValueError, TypeError):
        return None


def create_demo_token() -> str:
    expires = int(time.time()) + settings.auth_cookie_max_age
    return _sign(f"demo.{expires}")


def read_demo_token(token: str | None) -> bool:
    payload = _verify_signed_token(token) if token else None
    if not payload:
        return False
    try:
        mode, expires_text = payload.rsplit(".", 1)
        return mode == "demo" and int(expires_text) >= int(time.time())
    except (ValueError, TypeError):
        return False
