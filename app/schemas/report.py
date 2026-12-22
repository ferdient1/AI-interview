from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CategoryEvaluation(BaseModel):
    score: Optional[int] = Field(default=None, ge=0, le=100)
    explanation: str


class EvaluationOutput(BaseModel):
    role_knowledge: CategoryEvaluation
    answer_relevance: CategoryEvaluation
    clarity: CategoryEvaluation
    problem_solving: CategoryEvaluation
    resume_alignment: CategoryEvaluation
    strengths: list[str]
    improvements: list[str]
    recommendations: list[str]
    answer_feedback: list[dict] = Field(default_factory=list)


class CategoryScores(BaseModel):
    role_knowledge: dict
    answer_relevance: dict
    clarity: dict
    problem_solving: dict
    resume_alignment: dict


class ReportResponse(BaseModel):
    session_id: str
    candidate_name: str
    target_role: str
    interview_mode: str
    completed_at: datetime
    overall_score: int
    category_scores: CategoryScores
    strengths: list[str]
    improvements: list[str]
    recommendations: list[str]
    answer_feedback: list[dict]
    disclaimer: str

