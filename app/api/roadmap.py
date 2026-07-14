from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.resume import Resume
from app.models.roadmap import Roadmap
from app.services.roadmap_service import generate_roadmap
import json

router = APIRouter()


@router.post("/generate")
def create_roadmap(user_id: int):

    db: Session = SessionLocal()

    try:

        latest_resume = (
            db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.id.desc())
            .first()
        )

        if latest_resume is None:
            raise HTTPException(
                status_code=404,
                detail="Resume not found"
            )

        resume_text = f"""
Resume Score:
{latest_resume.resume_score}

Skills Found:
{json.loads(latest_resume.skills_found)}

Missing Skills:
{json.loads(latest_resume.missing_skills)}

Strengths:
{json.loads(latest_resume.strengths)}

Improvements:
{json.loads(latest_resume.improvements)}

Career Recommendation:
{latest_resume.career_recommendation}

Placement Readiness:
{latest_resume.placement_readiness}
"""

        roadmap_text = generate_roadmap(resume_text)

        roadmap = Roadmap(
            user_id=user_id,
            filename=latest_resume.filename,
            resume_summary=resume_text[:1000],
            missing_skills=latest_resume.missing_skills,
            roadmap_content=roadmap_text
        )

        db.add(roadmap)
        db.commit()
        db.refresh(roadmap)

        return {
            "success": True,
            "roadmap_id": roadmap.id,
            "roadmap": roadmap.roadmap_content
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()