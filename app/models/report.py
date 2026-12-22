from datetime import datetime
from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


class InterviewReport(Base):
    __tablename__ = "interview_reports"
    id = Column(String, primary_key=True)
    session_id = Column(String, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, unique=True)
    overall_score = Column(Integer, nullable=False)
    category_scores = Column(JSON, nullable=False)
    strengths = Column(JSON, nullable=False)
    improvements = Column(JSON, nullable=False)
    recommendations = Column(JSON, nullable=False)
    answer_feedback = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    session = relationship("InterviewSession", back_populates="report")

