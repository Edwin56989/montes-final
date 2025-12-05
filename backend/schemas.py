"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


# Document schemas
class DocumentResponse(BaseModel):
    doc_id: str
    filename: str
    text_preview: str
    page_count: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Question schemas
class Question(BaseModel):
    id: int
    text: str
    type: str  # "multiple_choice" or "open"
    options: Optional[List[str]] = None
    correct_answer: str
    explanation: str


class ExamResponse(BaseModel):
    exam_id: str
    questions: List[Question]
    
    class Config:
        from_attributes = True


# Answer schemas
class StudentAnswer(BaseModel):
    question_id: int
    answer: str


class SubmitAnswersRequest(BaseModel):
    answers: List[StudentAnswer]


# Result schemas
class QuestionResult(BaseModel):
    question_id: int
    question_text: str
    student_answer: str
    correct_answer: str
    score: float
    feedback: str


class ResultResponse(BaseModel):
    result_id: str
    score: float
    max_score: float
    percentage: float
    general_feedback: str
    question_results: List[QuestionResult]
    submitted_at: datetime
    
    class Config:
        from_attributes = True
