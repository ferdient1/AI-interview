from datetime import datetime
from uuid import uuid4
from sqlalchemy.orm import Session
from app.config import settings
from app.models.session import InterviewSession
from app.models.question import InterviewQuestion
from app.models.answer import InterviewAnswer
from app.schemas.interview import QuestionGeneration
from app.services.groq_service import GroqService


class InterviewError(RuntimeError):
    pass


def create_session(db: Session, name: str, role: str, mode: str) -> InterviewSession:
    session = InterviewSession(
        id=str(uuid4()),
        candidate_name=name.strip(),
        target_role=role.strip(),
        interview_mode=mode,
        status="created",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def start_session(db: Session, session_id: str) -> InterviewQuestion:
    session = db.get(InterviewSession, session_id)
    if not session:
        raise InterviewError("Interview session was not found.")
    if not session.resume_profile:
        raise InterviewError("Upload and process a resume before starting.")
    session.status = "in_progress"
    db.commit()
    return generate_next_question(db, session)


def generate_next_question(db: Session, session: InterviewSession) -> InterviewQuestion:
    existing = db.query(InterviewQuestion).filter_by(session_id=session.id).order_by(InterviewQuestion.question_order).all()
    if len(existing) >= settings.interview_question_count:
        raise InterviewError("The interview has reached its configured question count.")
    history = [
        {"question": q.question_text, "answer": q.answer.answer_text if q.answer else None}
        for q in existing
    ]
    output = GroqService().generate_question(
        session.target_role,
        session.resume_profile,
        history,
        QuestionGeneration,
    )
    question = InterviewQuestion(
        id=f"q_{uuid4().hex[:10]}",
        session_id=session.id,
        question_text=output.question,
        category=output.topic,
        question_order=len(existing) + 1,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def submit_answer(db: Session, session_id: str, question_id: str, answer_text: str) -> None:
    question = db.get(InterviewQuestion, question_id)
    if not question or question.session_id != session_id:
        raise InterviewError("Question does not belong to this interview.")
    if question.answer:
        raise InterviewError("This question has already been answered.")
    answer = InterviewAnswer(
        id=str(uuid4()),
        question_id=question_id,
        session_id=session_id,
        answer_text=answer_text.strip(),
    )
    db.add(answer)
    db.commit()


def end_session(db: Session, session_id: str) -> InterviewSession:
    session = db.get(InterviewSession, session_id)
    if not session:
        raise InterviewError("Interview session was not found.")
    session.status = "completed"
    session.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(session)
    return session

