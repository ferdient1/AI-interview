from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship
from app.database import Base


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"
    id = Column(String, primary_key=True)
    question_id = Column(String, ForeignKey("interview_questions.id", ondelete="CASCADE"), nullable=False, unique=True)
    session_id = Column(String, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    answer_text = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    question = relationship("InterviewQuestion", back_populates="answer")
    session = relationship("InterviewSession", back_populates="answers")

