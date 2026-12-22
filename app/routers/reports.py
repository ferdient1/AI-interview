from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.report import InterviewReport
from app.models.session import InterviewSession
from app.schemas.report import ReportResponse
from app.services.evaluation_service import evaluate_session
from app.services.groq_service import ProviderError

router = APIRouter(prefix="/api/interviews/{session_id}", tags=["reports"])


@router.post("/evaluate", response_model=ReportResponse)
def evaluate(session_id: str, db: Session = Depends(get_db)):
    try:
        report = evaluate_session(db, session_id)
        return report_response(report, db)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/report", response_model=ReportResponse)
def report(session_id: str, db: Session = Depends(get_db)):
    report = db.query(InterviewReport).filter_by(session_id=session_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="No report is available.")
    return report_response(report, db)


def report_response(report: InterviewReport, db: Session) -> ReportResponse:
    session = db.get(InterviewSession, report.session_id)
    return ReportResponse(
        session_id=report.session_id,
        candidate_name=session.candidate_name,
        target_role=session.target_role,
        interview_mode=session.interview_mode,
        completed_at=session.completed_at or report.created_at,
        overall_score=report.overall_score,
        category_scores=report.category_scores,
        strengths=report.strengths,
        improvements=report.improvements,
        recommendations=report.recommendations,
        answer_feedback=report.answer_feedback,
        disclaimer="AI-generated practice feedback; not a hiring decision.",
    )
