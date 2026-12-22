from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import InterviewSession, InterviewQuestion, InterviewAnswer, InterviewReport
from app.schemas.interview import QuestionGeneration
from app.services.interview_service import create_session, submit_answer


def test_session_and_answer_are_associated():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    session = create_session(db, "  Alex  ", " Python Developer ", "text")
    question = InterviewQuestion(
        id="q_001",
        session_id=session.id,
        question_text="Tell me about yourself.",
        category="introduction",
        question_order=1,
    )
    db.add(question)
    db.commit()
    submit_answer(db, session.id, question.id, "  I build Python applications.  ")
    answer = db.query(InterviewAnswer).one()
    assert session.candidate_name == "Alex"
    assert session.target_role == "Python Developer"
    assert answer.answer_text == "I build Python applications."


def test_question_generation_accepts_provider_metadata():
    output = QuestionGeneration.model_validate(
        {
            "type": "Python Developer",
            "question": "Can you describe your Python experience?",
            "topic": "Python Developer",
            "question_number": 1,
            "is_final_question": False,
        }
    )

    assert output.question == "Can you describe your Python experience?"
    assert output.topic == "Python Developer"
