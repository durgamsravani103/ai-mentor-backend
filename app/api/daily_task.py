from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.roadmap import Roadmap
from app.models.daily_task import DailyTask
from app.services.daily_task_service import generate_daily_tasks

router = APIRouter(prefix="/daily-task", tags=["Daily Tasks"])


@router.post("/generate")
def generate_tasks(user_id: int, db: Session = Depends(get_db)):

    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user_id)
        .order_by(Roadmap.id.desc())
        .first()
    )

    if not roadmap:
        raise HTTPException(status_code=404, detail="Roadmap not found")

    return generate_daily_tasks(db, user_id, roadmap.roadmap_content)



@router.get("/today")
def get_today_tasks(user_id: int, db: Session = Depends(get_db)):

    tasks = (
        db.query(DailyTask)
        .filter(DailyTask.user_id == user_id)
        .order_by(DailyTask.day.asc())
        .all()
    )

    return {
        "success": True,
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



@router.put("/complete/{task_id}")
def complete_task(task_id: int, db: Session = Depends(get_db)):

    task = db.query(DailyTask).filter(DailyTask.id == task_id).first()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = True

    db.commit()
    db.refresh(task)

    return {
        "success": True,
        "message": "Task completed"
    }