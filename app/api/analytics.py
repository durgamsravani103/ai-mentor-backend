from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.resume import Resume
from app.models.interview import Interview
from app.models.daily_task import DailyTask

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/{user_id}")
def get_analytics_data(user_id: int, db: Session = Depends(get_db)):
    # 1. Fetch resume history for improvement comparison
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == user_id)
        .order_by(Resume.id.asc())
        .all()
    )
    resume_history = [
        {
            "id": r.id,
            "filename": r.filename,
            "score": r.resume_score,
            "version": f"v{idx + 1}"
        }
        for idx, r in enumerate(resumes)
    ]
    
    # 2. Fetch interviews for score statistics
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == user_id)
        .order_by(Interview.interview_date.asc())
        .all()
    )
    
    interview_scores = [i.interview_score for i in interviews]
    avg_interview_score = round(sum(interview_scores) / len(interview_scores), 1) if interview_scores else 0.0
    
    interview_history = [
        {
            "id": i.id,
            "score": i.interview_score,
            "date": i.interview_date.strftime("%b %d") if i.interview_date else f"Attempt {idx+1}"
        }
        for idx, i in enumerate(interviews)
    ]

    # 3. Tasks analytics
    tasks = (
        db.query(DailyTask)
        .filter(DailyTask.user_id == user_id)
        .all()
    )
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.status)
    pending_tasks = total_tasks - completed_tasks
    completion_rate = round((completed_tasks / total_tasks) * 100, 1) if total_tasks > 0 else 0.0
    
    # Track task completion status per day
    task_days = {}
    for t in tasks:
        day_label = f"Day {t.day}"
        if day_label not in task_days:
            task_days[day_label] = {"total": 0, "completed": 0}
        task_days[day_label]["total"] += 1
        if t.status:
            task_days[day_label]["completed"] += 1
            
    daily_progress = [
        {
            "day": label,
            "total": stats["total"],
            "completed": stats["completed"]
        }
        for label, stats in sorted(task_days.items(), key=lambda x: int(x[0].split(" ")[1]) if x[0].split(" ")[1].isdigit() else 0)
    ]

    return {
        "success": True,
        "average_interview_score": avg_interview_score,
        "resume_history": resume_history,
        "interview_history": interview_history,
        "tasks_summary": {
            "total": total_tasks,
            "completed": completed_tasks,
            "pending": pending_tasks,
            "completion_rate": completion_rate
        },
        "daily_progress": daily_progress
    }
