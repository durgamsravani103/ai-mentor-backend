
import json
import re

from app.ai.gemini_client import generate_text
from app.models.daily_task import DailyTask
from app.models.resume import Resume
from app.models.onboarding import Onboarding


def generate_daily_tasks(db, user_id: int, roadmap):

    try:
        # Get latest resume
        resume = (
            db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.id.desc())
            .first()
        )

        if not resume:
            return {
                "success": False,
                "error": "Please upload your resume first."
            }

        # Get target role
        onboarding = (
            db.query(Onboarding)
            .filter(Onboarding.user_id == user_id)
            .first()
        )

        target_role = (
            onboarding.target_role
            if onboarding and onboarding.target_role
            else "Software Developer"
        )

        # Read existing skills
        skills = []
        if resume.skills_found:
            try:
                skills = json.loads(resume.skills_found)
            except (json.JSONDecodeError, TypeError):
                skills = [
                    s.strip()
                    for s in resume.skills_found.split(",")
                    if s.strip()
                ]

        # Read missing skills
        missing_skills = []
        if resume.missing_skills:
            try:
                missing_skills = json.loads(resume.missing_skills)
            except (json.JSONDecodeError, TypeError):
                missing_skills = [
                    s.strip()
                    for s in resume.missing_skills.split(",")
                    if s.strip()
                ]

        # Generate exactly 30 tasks
        prompt = f"""
You are an expert AI Career Mentor.

Generate exactly 30 personalized daily learning tasks.

TARGET ROLE:
{target_role}

SKILLS FOUND IN RESUME:
{json.dumps(skills)}

MISSING SKILLS:
{json.dumps(missing_skills)}

30-DAY CAREER ROADMAP:
{roadmap}

RULES:

1. Generate exactly 30 different tasks.
2. Generate one task for each day from Day 1 to Day 30.
3. Follow the roadmap in the correct order.
4. Prioritize missing skills.
5. Include practical coding exercises.
6. Include project implementation tasks.
7. Include interview preparation.
8. Do not repeat tasks.
9. Each task must be achievable in one day.
10. Do not introduce unrelated technologies.
11. Do not use generic labels like Task 1 or Task 2.
12. Generate meaningful task descriptions.

Return ONLY valid JSON:

{{
    "tasks": [
        {{
            "day": 1,
            "task": "Actual practical learning activity"
        }}
    ]
}}

The tasks array must contain exactly 30 objects.
Include every day from 1 to 30 exactly once.
"""

        response = generate_text(prompt)

        cleaned = (
            response.replace("```json", "")
            .replace("```", "")
            .strip()
        )

        data = json.loads(cleaned)
        generated_tasks = data.get("tasks", [])

        if not isinstance(generated_tasks, list):
            raise ValueError("Invalid AI task response")

        if len(generated_tasks) != 30:
            raise ValueError("AI must generate exactly 30 tasks")

        task_map = {}

        for item in generated_tasks:

            if not isinstance(item, dict):
                raise ValueError("Invalid task format")

            day = item.get("day")
            task = item.get("task")

            if not isinstance(day, int) or not isinstance(task, str):
                raise ValueError("Invalid day or task")

            if day < 1 or day > 30:
                raise ValueError("Invalid day number")

            if not task.strip():
                raise ValueError("Empty task generated")

            if day in task_map:
                raise ValueError("Duplicate day generated")

            task_map[day] = task.strip()

        if set(task_map.keys()) != set(range(1, 31)):
            raise ValueError("Some days are missing")

        # Delete only this user's previous tasks
        db.query(DailyTask).filter(
            DailyTask.user_id == user_id
        ).delete(synchronize_session=False)

        # Save 30 tasks
        for day in range(1, 31):

            db.add(
                DailyTask(
                    user_id=user_id,
                    task=task_map[day],
                    status=False,
                    day=day
                )
            )

        db.commit()

        return {
            "success": True,
            "total_days": 30,
            "completed_days": 0,
            "tasks": [
                {
                    "day": day,
                    "task": task_map[day],
                    "status": False
                }
                for day in range(1, 31)
            ]
        }

    except Exception as e:

        db.rollback()

        return {
            "success": False,
            "error": str(e)
        }
