import json
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resume import Resume
from app.models.interview import Interview
from app.schemas.interview import (
    StartInterviewRequest,
    AnswerRequest
)
from app.services.interview_service import (
    generate_first_question,
    evaluate_answer
)

router = APIRouter()


@router.post("/interview/start")
def start_interview(
    request: StartInterviewRequest,
    db: Session = Depends(get_db)
):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == request.user_id)
        .order_by(Resume.id.desc())
        .first()
    )

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume analysis not found."
        )

    resume_text = f"""
Skills:
{resume.skills_found}

Missing Skills:
{resume.missing_skills}

Strengths:
{resume.strengths}

Improvements:
{resume.improvements}

Career Recommendation:
{resume.career_recommendation}
"""

    result = generate_first_question(resume_text)

    if not result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=result.get("message", "Failed to generate interview question.")
        )

    return {
        "success": True,
        "question": result["question"]
    }


@router.post("/interview/answer")
def submit_answer(
    request: AnswerRequest,
    db: Session = Depends(get_db)
):
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == request.user_id)
        .order_by(Resume.id.desc())
        .first()
    )

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume analysis not found."
        )

    resume_text = f"""
Skills:
{resume.skills_found}

Missing Skills:
{resume.missing_skills}

Strengths:
{resume.strengths}

Improvements:
{resume.improvements}

Career Recommendation:
{resume.career_recommendation}
"""

    result = evaluate_answer(
        resume_text=resume_text,
        question=request.question,
        answer=request.answer
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=result.get("message", "Failed to evaluate answer.")
        )

    # Save interview answer to the database
    interview_attempt = Interview(
        user_id=request.user_id,
        question=request.question,
        answer=request.answer,
        interview_score=result["score"],
        feedback=result["feedback"],
        strengths=json.dumps(result["strengths"]) if isinstance(result["strengths"], list) else str(result["strengths"]),
        improvements=json.dumps(result["improvements"]) if isinstance(result["improvements"], list) else str(result["improvements"])
    )
    db.add(interview_attempt)
    db.commit()
    db.refresh(interview_attempt)

    return {
        "success": True,
        "score": result["score"],
        "feedback": result["feedback"],
        "strengths": result["strengths"],
        "improvements": result["improvements"],
        "next_question": result.get("next_question")
    }


@router.get("/interview/history/{user_id}")
def get_interview_history(
    user_id: int,
    db: Session = Depends(get_db)
):
    history = (
        db.query(Interview)
        .filter(Interview.user_id == user_id)
        .order_by(Interview.interview_date.desc())
        .all()
    )

    return {
        "success": True,
        "history": [
            {
                "id": item.id,
                "question": item.question,
                "answer": item.answer,
                "score": item.interview_score,
                "feedback": item.feedback,
                "strengths": json.loads(item.strengths) if (item.strengths and item.strengths.startswith("[")) else item.strengths,
                "improvements": json.loads(item.improvements) if (item.improvements and item.improvements.startswith("[")) else item.improvements,
                "interview_date": item.interview_date.isoformat() if item.interview_date else None
            }
            for item in history
        ]
    }