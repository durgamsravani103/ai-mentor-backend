import json
import re

from app.database import SessionLocal
from app.models.resume import Resume
from app.models.roadmap import Roadmap
from app.models.daily_task import DailyTask
from app.models.interview import Interview


def get_dashboard_data(user_id: int):
    db = SessionLocal()
    try:
        latest_resume = (
            db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.id.desc())
            .first()
        )

        latest_roadmap = (
            db.query(Roadmap)
            .filter(Roadmap.user_id == user_id)
            .order_by(Roadmap.id.desc())
            .first()
        )

        today_tasks_list = (
            db.query(DailyTask)
            .filter(DailyTask.user_id == user_id)
            .all()
        )

        interviews = (
            db.query(Interview)
            .filter(Interview.user_id == user_id)
            .all()
        )

        # Resume Calculations
        resume_score = latest_resume.resume_score if latest_resume else 0
        placement_percentage = 0
        if latest_resume:
            match = re.search(r"\d+", latest_resume.placement_readiness)
            if match:
                placement_percentage = int(match.group())

        overall_ai_score = int((resume_score + placement_percentage) / 2) if latest_resume else 0

        # Roadmap calculations
        roadmap_progress = latest_roadmap.progress_percentage if latest_roadmap else 0

        # Tasks Calculations
        total_tasks = len(today_tasks_list)
        completed_tasks = sum(1 for t in today_tasks_list if t.status)
        pending_tasks_list = [t.task for t in today_tasks_list if not t.status]

        # Interview calculations
        if interviews:
            interview_average = round(sum(i.interview_score for i in interviews) / len(interviews), 1)
        else:
            interview_average = 0.0

        # Skills and suggestions lists
        def safe_json_loads(field):
            if not field:
                return []
            try:
                return json.loads(field)
            except Exception:
                return []

        skills_found = safe_json_loads(latest_resume.skills_found) if latest_resume else []
        missing_skills = safe_json_loads(latest_resume.missing_skills) if latest_resume else []
        strengths = safe_json_loads(latest_resume.strengths) if latest_resume else []
        improvements = safe_json_loads(latest_resume.improvements) if latest_resume else []
        career_recommendation = latest_resume.career_recommendation if latest_resume else "Please upload your resume to get career recommendations."

        return {
            "user_id": user_id,
            "resume_score": resume_score,
            "placement_readiness": placement_percentage,
            "overall_ai_score": overall_ai_score,
            "roadmap_progress": roadmap_progress,
            "today_tasks": {
                "total": total_tasks,
                "completed": completed_tasks,
                "pending_tasks": pending_tasks_list
            },
            "interview_average": interview_average,
            "skills_found": skills_found,
            "missing_skills": missing_skills,
            "strengths": strengths,
            "improvements": improvements,
            "career_recommendation": career_recommendation
        }
    finally:
        db.close()