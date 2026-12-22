from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import settings
from app.models.session import InterviewSession
from app.schemas.interview import (
    AnswerRequest,
    AnswerResponse,
    CloseAvatarRequest,
    CreateInterviewRequest,
    EndInterviewRequest,
    NextQuestionRequest,
    QuestionResponse,
    SessionResponse,
    StartInterviewRequest,
    StartInterviewResponse,
    UpdateInterviewRequest,
)
from app.services.avatar_service import AvatarService, AvatarUnavailable
from app.services.groq_service import ProviderError
from app.services.interview_service import (
    InterviewError,
    create_session,
    end_session,
    generate_next_question,
    start_session,
    submit_answer,
)

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


def question_dict(question):
    return {
        "question_id": question.id,
        "question": question.question_text,
        "topic": question.category,
        "question_number": question.question_order,
        "is_final_question": question.question_order >= settings.interview_question_count,
    }


@router.post("", response_model=SessionResponse)
def create(request: CreateInterviewRequest, db: Session = Depends(get_db)):
    name = request.name.strip()
    role = request.target_role.strip()
    if not name or not role:
        raise HTTPException(status_code=400, detail="Name and target role are required.")
    session = create_session(db, name, role, request.interview_mode)
    return SessionResponse(session_id=session.id, status="created", message="Interview session created")


@router.post("/{session_id}/start", response_model=StartInterviewResponse)
def start(session_id: str, request: StartInterviewRequest, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    session.interview_mode = request.interview_mode
    db.commit()
    try:
        question = start_session(db, session_id)
        avatar = None
        if request.interview_mode == "video":
            avatar = AvatarService().create_session(question.question_text)
        return StartInterviewResponse(
            status="in_progress",
            question=question_dict(question),
            avatar_available=bool(avatar),
            avatar_session_id=avatar["session_id"] if avatar else None,
            embed_url=avatar["embed_url"] if avatar else None,
        )
    except AvatarUnavailable as exc:
        return StartInterviewResponse(
            status="avatar_unavailable",
            question={},
            avatar_available=False,
            message=str(exc),
        )
    except (InterviewError, ProviderError, AvatarUnavailable) as exc:
        raise HTTPException(status_code=400 if isinstance(exc, InterviewError) else 503, detail=str(exc))


@router.patch("/{session_id}")
def update_session(session_id: str, request: UpdateInterviewRequest, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    session.target_role = request.target_role.strip()
    if not session.target_role:
        raise HTTPException(status_code=400, detail="Target role is required.")
    db.commit()
    return {"status": "updated", "target_role": session.target_role}


@router.post("/{session_id}/answer", response_model=AnswerResponse)
def answer(session_id: str, request: AnswerRequest, db: Session = Depends(get_db)):
    try:
        submit_answer(db, session_id, request.question_id, request.answer)
        return AnswerResponse(status="accepted", next_action="generate_next_question")
    except InterviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{session_id}/next-question", response_model=QuestionResponse)
def next_question(
    session_id: str,
    request: NextQuestionRequest,
    db: Session = Depends(get_db),
):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    try:
        question = generate_next_question(db, session)
        embed_url = None
        if session.interview_mode == "video":
            avatar = AvatarService().create_session(question.question_text)
            embed_url = avatar["embed_url"]
            if request.avatar_session_id:
                try:
                    AvatarService().close_session(request.avatar_session_id)
                except AvatarUnavailable:
                    pass
        return QuestionResponse(
            status="ready",
            question=question_dict(question),
            embed_url=embed_url,
            avatar_session_id=avatar["session_id"] if session.interview_mode == "video" else None,
        )
    except InterviewError as exc:
        return QuestionResponse(status="completed", message=str(exc))
    except AvatarUnavailable as exc:
        return QuestionResponse(
            status="ready",
            question=question_dict(question),
            message=str(exc),
        )
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/{session_id}/end")
def end(
    session_id: str,
    request: EndInterviewRequest,
    db: Session = Depends(get_db),
):
    try:
        session = end_session(db, session_id)
        if request.avatar_session_id:
            try:
                AvatarService().close_session(request.avatar_session_id)
            except AvatarUnavailable as exc:
                return {
                    "status": session.status,
                    "message": "Interview ended.",
                    "warning": str(exc),
                }
        return {"status": session.status, "message": "Interview ended. Evaluation is ready."}
    except InterviewError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{session_id}/avatar/close")
def close_avatar(
    session_id: str,
    request: CloseAvatarRequest,
    db: Session = Depends(get_db),
):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    try:
        AvatarService().close_session(request.avatar_session_id)
        return {"status": "closed"}
    except AvatarUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.delete("/{session_id}")
def delete(session_id: str, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    db.delete(session)
    db.commit()
    return {"status": "deleted"}

