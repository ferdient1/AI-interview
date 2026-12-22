from io import BytesIO
from pypdf import PdfWriter
from app.utils.pdf_validator import PdfValidationError, validate_pdf


def make_pdf() -> bytes:
    output = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(output)
    return output.getvalue()


def test_pdf_validation_accepts_pdf():
    validate_pdf(make_pdf(), "resume.pdf", 5 * 1024 * 1024)


def test_pdf_validation_rejects_wrong_extension():
    try:
        validate_pdf(make_pdf(), "resume.txt", 5 * 1024 * 1024)
        assert False, "Expected PdfValidationError"
    except PdfValidationError:
        pass


def test_pdf_validation_rejects_bad_content():
    try:
        validate_pdf(b"not a pdf", "resume.pdf", 5 * 1024 * 1024)
        assert False, "Expected PdfValidationError"
    except PdfValidationError:
        pass
