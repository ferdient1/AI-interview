from datetime import datetime
from uuid import uuid4
from sqlalchemy.orm import Session
from app.models.session import InterviewSession
from app.models.question import InterviewQuestion
from app.models.report import InterviewReport
from app.schemas.report import EvaluationOutput
from app.services.groq_service import GroqService
from app.utils.scoring import calculate_weighted_score


def evaluate_session(db: Session, session_id: str) -> InterviewReport:
    session = db.get(InterviewSession, session_id)
    if not session:
        raise RuntimeError("Interview session was not found.")
    questions = db.query(InterviewQuestion).filter_by(session_id=session_id).order_by(InterviewQuestion.question_order).all()
    pairs = [
        {"question": q.question_text, "answer": q.answer.answer_text if q.answer else None}
        for q in questions
    ]
    if not any(pair["answer"] for pair in pairs):
        raise RuntimeError("At least one answer is required for evaluation.")
    output = GroqService().evaluate_answers(session.target_role, session.resume_profile, pairs, EvaluationOutput)
    category_map = {
        "role_knowledge": output.role_knowledge,
        "answer_relevance": output.answer_relevance,
        "clarity": output.clarity,
        "problem_solving": output.problem_solving,
        "resume_alignment": output.resume_alignment,
    }
    score_map = {key: value.score for key, value in category_map.items()}
    overall = calculate_weighted_score(score_map)
    category_json = {
        key: {"score": value.score, "explanation": value.explanation}
        for key, value in category_map.items()
    }
    existing = db.query(InterviewReport).filter_by(session_id=session_id).first()
    if existing:
        db.delete(existing)
    report = InterviewReport(
        id=str(uuid4()),
        session_id=session_id,
        overall_score=overall,
        category_scores=category_json,
        strengths=output.strengths,
        improvements=output.improvements,
        recommendations=output.recommendations,
        answer_feedback=output.answer_feedback,
        created_at=datetime.utcnow(),
    )
    session.status = "completed"
    session.completed_at = datetime.utcnow()
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
