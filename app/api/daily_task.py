
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.roadmap import Roadmap
from app.models.daily_task import DailyTask
from app.services.daily_task_service import generate_daily_tasks

router = APIRouter(prefix="/daily-task", tags=["Daily Tasks"])


# Generate 30 personalized daily tasks
@router.post("/generate")
def generate_tasks(user_id: int, db: Session = Depends(get_db)):

    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user_id)
        .order_by(Roadmap.id.desc())
        .first()
    )

    if not roadmap:
        raise HTTPException(
            status_code=404,
            detail="Roadmap not found. Generate roadmap first."
        )

    result = generate_daily_tasks(
        db,
        user_id,
        roadmap.roadmap_content
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=result.get("error", "Daily task generation failed")
        )

    return result


# Get all daily tasks for a user
@router.get("/today")
def get_today_tasks(user_id: int, db: Session = Depends(get_db)):

    tasks = (
        db.query(DailyTask)
        .filter(DailyTask.user_id == user_id)
        .order_by(DailyTask.day.asc())
        .all()
    )

    completed_count = sum(1 for task in tasks if task.status)

    return {
        "success": True,
        "total_tasks": len(tasks),
        "completed_tasks": completed_count,
        "pending_tasks": len(tasks) - completed_count,
        "progress": round(
            (completed_count / len(tasks)) * 100, 2
        ) if tasks else 0,
        "tasks": [
            {
                "id": t.id,
                "task": t.task,
                "status": t.status,
                "day": t.day
            }
            for t in tasks
        ]
    }


# Mark a task as completed
@router.put("/complete/{task_id}")
def complete_task(
    task_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):

    task = (
        db.query(DailyTask)
        .filter(
            DailyTask.id == task_id,
            DailyTask.user_id == user_id
        )
        .first()
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    if task.status:
        return {
            "success": True,
            "message": "Task already completed"
        }

    task.status = True

    db.commit()
    db.refresh(task)

    return {
        "success": True,
        "message": "Task completed successfully",
        "task_id": task.id,
        "day": task.day,
        "status": task.status
    }
