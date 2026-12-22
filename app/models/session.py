from datetime import datetime
from sqlalchemy import JSON, Column, DateTime, String
from sqlalchemy.orm import relationship
from app.database import Base


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    id = Column(String, primary_key=True)
    candidate_name = Column(String, nullable=False)
    target_role = Column(String, nullable=False)
    interview_mode = Column(String, nullable=False)
    resume_profile = Column(JSON, nullable=True)
    status = Column(String, nullable=False, default="created")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    questions = relationship("InterviewQuestion", back_populates="session", cascade="all, delete-orphan")
    answers = relationship("InterviewAnswer", back_populates="session", cascade="all, delete-orphan")
    report = relationship("InterviewReport", back_populates="session", uselist=False, cascade="all, delete-orphan")

