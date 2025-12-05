"""
FastAPI Backend - Main Application
Complete REST API for AI Evaluation System
"""
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import shutil
import os
import json
from pathlib import Path

from database import get_db, init_db
from models import Document, Exam, Result
from schemas import (
    DocumentResponse, ExamResponse, SubmitAnswersRequest, 
    ResultResponse, Question, QuestionResult
)
from pdf_service import PDFService
from llm_service import LLMService

# Initialize FastAPI app
app = FastAPI(
    title="AI Evaluation System API",
    description="Backend API for generating and grading exams from PDFs",
    version="1.0.0"
)

# CORS middleware (adjust for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
pdf_service = PDFService()
llm_service = LLMService()

# Ensure upload directory exists
UPLOAD_DIR = Path("./data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()
    print("✅ Database initialized")
    print("🚀 Server ready at http://127.0.0.1:8000")
    print("📚 API docs at http://127.0.0.1:8000/docs")


@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "name": "AI Evaluation System API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.post("/api/pdf/upload", response_model=DocumentResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload PDF and extract text content.
    
    Returns document info including ID for generating questions.
    """
    # Validate file is PDF
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    # Save uploaded file
    file_path = UPLOAD_DIR / file.filename
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
    
    # Validate PDF
    if not pdf_service.validate_pdf(str(file_path)):
        file_path.unlink()  # Delete invalid file
        raise HTTPException(status_code=400, detail="Invalid PDF file")
    
    # Extract text
    try:
        content, page_count = pdf_service.extract_text(str(file_path))
    except Exception as e:
        file_path.unlink()
        raise HTTPException(status_code=500, detail=str(e))
    
    # Save to database
    doc = Document(
        filename=file.filename,
        content=content,
        page_count=page_count
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    
    # Return response
    return DocumentResponse(
        doc_id=doc.id,
        filename=doc.filename,
        text_preview=content[:200] + "..." if len(content) > 200 else content,
        page_count=doc.page_count,
        created_at=doc.created_at
    )


@app.post("/api/questions/generate/{doc_id}", response_model=ExamResponse)
async def generate_questions(
    doc_id: str,
    db: Session = Depends(get_db)
):
    """
    Generate 5 questions from a document using AI.
    
    Returns exam ID and list of 5 questions.
    """
    # Get document
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Generate questions using LLM
    try:
        questions = llm_service.generate_questions(doc.content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating questions: {str(e)}")
    
    # Save exam to database
    exam = Exam(
        doc_id=doc_id,
        questions=json.dumps(questions, ensure_ascii=False)
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    
    # Parse questions for response
    questions_objs = [Question(**q) for q in questions]
    
    return ExamResponse(
        exam_id=exam.id,
        questions=questions_objs
    )


@app.post("/api/exam/submit/{exam_id}", response_model=ResultResponse)
async def submit_exam(
    exam_id: str,
    submission: SubmitAnswersRequest,
    db: Session = Depends(get_db)
):
    """
    Submit exam answers for grading.
    
    Returns graded results with feedback.
    """
    # Get exam
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Parse questions
    questions = json.loads(exam.questions)
    
    # Convert student answers to dict format
    student_answers_list = [
        {
            "question_id": ans.question_id,
            "answer": ans.answer
        }
        for ans in submission.answers
    ]
    
    # Grade using LLM
    try:
        grading_result = llm_service.grade_answers(questions, student_answers_list)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error grading answers: {str(e)}")
    
    # Save result to database
    result = Result(
        exam_id=exam_id,
        answers=json.dumps(student_answers_list, ensure_ascii=False),
        score=grading_result["total_score"],
        feedback=grading_result["general_feedback"],
        details=json.dumps(grading_result["question_results"], ensure_ascii=False)
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    
    # Build response
    question_results = []
    for qr in grading_result["question_results"]:
        # Find question text
        q = next((q for q in questions if q["id"] == qr["question_id"]), None)
        question_results.append(QuestionResult(
            question_id=qr["question_id"],
            question_text=q["text"] if q else "",
            student_answer=qr["student_answer"],
            correct_answer=qr["correct_answer"],
            score=qr["score"],
            feedback=qr["feedback"]
        ))
    
    return ResultResponse(
        result_id=result.id,
        score=result.score,
        max_score=grading_result["max_score"],
        percentage=grading_result["percentage"],
        general_feedback=result.feedback,
        question_results=question_results,
        submitted_at=result.submitted_at
    )


@app.get("/api/results/{result_id}", response_model=ResultResponse)
async def get_result(
    result_id: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed results for a specific exam submission.
    """
    result = db.query(Result).filter(Result.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    # Get exam for questions
    exam = db.query(Exam).filter(Exam.id == result.exam_id).first()
    questions = json.loads(exam.questions)
    
    # Parse details
    details = json.loads(result.details)
    
    # Build question results
    question_results = []
    for qr in details:
        q = next((q for q in questions if q["id"] == qr["question_id"]), None)
        question_results.append(QuestionResult(
            question_id=qr["question_id"],
            question_text=q["text"] if q else "",
            student_answer=qr["student_answer"],
            correct_answer=qr["correct_answer"],
            score=qr["score"],
            feedback=qr["feedback"]
        ))
    
    # Calculate percentage
    max_score = 5.0
    percentage = (result.score / max_score) * 100
    
    return ResultResponse(
        result_id=result.id,
        score=result.score,
        max_score=max_score,
        percentage=percentage,
        general_feedback=result.feedback,
        question_results=question_results,
        submitted_at=result.submitted_at
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
