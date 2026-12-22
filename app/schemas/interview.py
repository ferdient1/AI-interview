from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CreateInterviewRequest(BaseModel):
    name: str = Field(min_length=1)
    target_role: str = Field(min_length=1)
    interview_mode: Literal["text", "video"] = "text"


class SessionResponse(BaseModel):
    session_id: str
    status: str
    message: str


class StartInterviewRequest(BaseModel):
    interview_mode: Literal["text", "video"] = "text"


class UpdateInterviewRequest(BaseModel):
    target_role: str = Field(min_length=1)


class StartInterviewResponse(BaseModel):
    status: str
    question: dict
    avatar_available: bool = False
    avatar_session_id: str | None = None
    embed_url: str | None = None
    message: str | None = None


class AnswerRequest(BaseModel):
    question_id: str
    answer: str = Field(min_length=1)


class NextQuestionRequest(BaseModel):
    avatar_session_id: str | None = None


class EndInterviewRequest(BaseModel):
    avatar_session_id: str | None = None


class CloseAvatarRequest(BaseModel):
    avatar_session_id: str


class AnswerResponse(BaseModel):
    status: str
    next_action: str


class QuestionResponse(BaseModel):
    status: str
    question: dict | None = None
    message: str | None = None
    embed_url: str | None = None
    avatar_session_id: str | None = None


class QuestionGeneration(BaseModel):
    question: str = Field(min_length=1)
    topic: str


class SessionDetail(BaseModel):
    session_id: str
    candidate_name: str
    target_role: str
    interview_mode: str
    status: str
    created_at: datetime

