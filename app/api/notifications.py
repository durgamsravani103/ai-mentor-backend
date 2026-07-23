import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.resume import Resume
from app.models.interview import Interview
from app.models.daily_task import DailyTask

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("/{user_id}")
def get_user_notifications(user_id: int, db: Session = Depends(get_db)):
    notifications = []
    
    # 1. Check if resume exists
    resume = db.query(Resume).filter(Resume.user_id == user_id).first()
    if not resume:
        notifications.append({
            "id": "resume-missing",
            "type": "warning",
            "message": "Please upload a resume to get your personalized roadmap and daily study tasks.",
            "action_link": "/resume"
        })
        
    # 2. Check for daily tasks
    tasks = db.query(DailyTask).filter(DailyTask.user_id == user_id).all()
    if resume and not tasks:
        notifications.append({
            "id": "tasks-missing",
            "type": "info",
            "message": "Click to generate today's learning and practice tasks from your roadmap.",
            "action_link": "/daily-task"
        })
    elif tasks:
        pending_count = sum(1 for t in tasks if not t.status)
        if pending_count > 0:
            notifications.append({
                "id": "tasks-pending",
                "type": "info",
                "message": f"You have {pending_count} pending study tasks for today! Keep up the momentum.",
                "action_link": "/daily-task"
            })
            
    # 3. Check for mock interview reminders
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == user_id)
        .order_by(Interview.interview_date.desc())
        .all()
    )
    if not interviews:
        notifications.append({
            "id": "interview-missing",
            "type": "info",
            "message": "Conduct your first AI Mock Interview to check your placement readiness.",
            "action_link": "/interview"
        })
    else:
        last_attempt = interviews[0].interview_date
        if last_attempt:
            delta = datetime.datetime.utcnow() - last_attempt
            if delta.days >= 3:
                notifications.append({
                    "id": "interview-reminder",
                    "type": "info",
                    "message": f"It has been {delta.days} days since your last mock interview. Practice makes perfect!",
                    "action_link": "/interview"
                })
                
    return {
        "success": True,
        "notifications": notifications
    }
