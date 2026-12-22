import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "allam-2-7b")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./interview_app.db")
    max_resume_size_mb: int = int(os.getenv("MAX_RESUME_SIZE_MB", "5"))
    interview_question_count: int = int(os.getenv("INTERVIEW_QUESTION_COUNT", "8"))
    groq_timeout_seconds: float = float(os.getenv("GROQ_TIMEOUT_SECONDS", "30"))
    beyond_presence_api_key: str = os.getenv("BEYOND_PRESENCE_API_KEY", "")
    beyond_presence_api_url: str = os.getenv("BEYOND_PRESENCE_API_URL", "") or "https://api.bey.dev"
    beyond_presence_avatar_id: str = (
        os.getenv("BEYOND_PRESENCE_AVATAR_ID", "")
        or "a419145d-4042-42d0-8f24-e77b74dbe162"
    )
    auth_secret_key: str = os.getenv("AUTH_SECRET_KEY", "")
    auth_cookie_secure: bool = os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true"
    auth_cookie_max_age: int = int(os.getenv("AUTH_COOKIE_MAX_AGE", "604800"))


settings = Settings()

