from pypdf import PdfReader
from io import BytesIO


class PdfValidationError(ValueError):
    pass


def validate_pdf(data: bytes, filename: str, max_bytes: int) -> None:
    if not filename.lower().endswith(".pdf"):
        raise PdfValidationError("Only PDF files are accepted.")
    if not data:
        raise PdfValidationError("The uploaded PDF is empty.")
    if len(data) > max_bytes:
        raise PdfValidationError("The PDF exceeds the configured size limit.")
    if not data.startswith(b"%PDF"):
        raise PdfValidationError("The file content is not a valid PDF.")
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise PdfValidationError("Password-protected PDFs are not supported.")
        if len(reader.pages) == 0:
            raise PdfValidationError("The PDF does not contain any pages.")
    except PdfValidationError:
        raise
    except Exception as exc:
        raise PdfValidationError("The PDF is corrupt or unreadable.") from exc

