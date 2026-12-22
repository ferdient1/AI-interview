import re
from io import BytesIO
from pypdf import PdfReader
from app.config import settings
from app.schemas.resume import ResumeProfile
from app.services.groq_service import GroqService
from app.utils.pdf_validator import PdfValidationError, validate_pdf


class ResumeProcessingError(RuntimeError):
    pass


def normalize_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_resume_text(data: bytes, filename: str) -> str:
    validate_pdf(data, filename, settings.max_resume_size_mb * 1024 * 1024)
    try:
        reader = PdfReader(BytesIO(data))
        text = normalize_text(" ".join(page.extract_text() or "" for page in reader.pages))
    except PdfValidationError:
        raise
    except Exception as exc:
        raise ResumeProcessingError("The PDF could not be read.") from exc
    if len(text) < 80:
        raise ResumeProcessingError("No useful text was found. The PDF may be scanned or image-only.")
    return text


def process_resume(data: bytes, filename: str) -> tuple[ResumeProfile, list[str]]:
    try:
        text = extract_resume_text(data, filename)
        profile = GroqService().extract_resume_profile(text, ResumeProfile)
        warnings = []
        if len(text) < 250:
            warnings.append("The resume contains limited text; review the extracted summary.")
        return profile, warnings
    except PdfValidationError as exc:
        raise ResumeProcessingError(str(exc)) from exc

