import json
import re

from app.database import SessionLocal
from app.models.resume import Resume


def get_dashboard_data(user_id: int):

    db = SessionLocal()

    try:

        latest_resume = (
            db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.id.desc())
            .first()
        )

        if not latest_resume:
            return {
                "message": "No Resume Found"
            }

        resume_score = latest_resume.resume_score

        placement_readiness = latest_resume.placement_readiness

        match = re.search(r"\d+", placement_readiness)

        if match:
            placement_percentage = int(match.group())
        else:
            placement_percentage = 0

        overall_ai_score = int(
            (resume_score + placement_percentage) / 2
        )

        return {

            "user_id": user_id,

            "resume_score": resume_score,

            "placement_readiness": placement_percentage,

            "overall_ai_score": overall_ai_score,

            "skills_found": json.loads(
                latest_resume.skills_found
            ),

            "missing_skills": json.loads(
                latest_resume.missing_skills
            ),

            "strengths": json.loads(
                latest_resume.strengths
            ),

            "improvements": json.loads(
                latest_resume.improvements
            ),

            "career_recommendation":
                latest_resume.career_recommendation

        }

    finally:
        db.close()