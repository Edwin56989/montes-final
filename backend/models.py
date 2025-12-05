"""
SQLAlchemy database models
"""
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from database import Base
import uuid


class Document(Base):
    """Stores uploaded PDF documents and extracted content"""
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)  # Extracted text from PDF
    page_count = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Exam(Base):
    """Stores generated exams with questions"""
    __tablename__ = "exams"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    doc_id = Column(String, ForeignKey("documents.id"), nullable=False)
    questions = Column(Text, nullable=False)  # JSON string with questions array
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Result(Base):
    """Stores exam results and grading"""
    __tablename__ = "results"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_id = Column(String, ForeignKey("exams.id"), nullable=False)
    answers = Column(Text, nullable=False)  # JSON string with student answers
    score = Column(Float, nullable=False)
    feedback = Column(Text, nullable=False)  # General feedback
    details = Column(Text, nullable=False)  # JSON string with question-by-question results
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
