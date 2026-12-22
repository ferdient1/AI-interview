from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.session import InterviewSession
from app.schemas.resume import ResumeResponse
from app.services.groq_service import ProviderError
from app.services.resume_service import ResumeProcessingError, process_resume

router = APIRouter(prefix="/api/interviews/{session_id}", tags=["resume"])


@router.post("/resume", response_model=ResumeResponse)
async def upload_resume(session_id: str, file: UploadFile, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    try:
        data = await file.read()
        profile, warnings = process_resume(data, file.filename or "")
        session.resume_profile = profile.model_dump()
        db.commit()
        return ResumeResponse(
            status="processed",
            profile=profile,
            summary=profile.summary,
            warnings=warnings,
        )
    except ResumeProcessingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/resume", response_model=ResumeResponse)
def get_resume(session_id: str, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    if not session.resume_profile:
        raise HTTPException(status_code=404, detail="No processed resume was found.")
    profile = session.resume_profile
    return ResumeResponse(
        status="processed",
        profile=profile,
        summary=profile.get("summary", ""),
        warnings=[],
    )
