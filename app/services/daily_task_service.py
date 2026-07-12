import json
from app.ai.gemini_client import generate_text
from app.models.daily_task import DailyTask


def generate_daily_tasks(db, user_id: int, roadmap):

    # ❗ NO f-string (THIS FIXES YOUR ERROR COMPLETELY)
    prompt = """
You are an AI Career Mentor.

Based on this roadmap:

{roadmap}

Generate 5 daily learning tasks.

Return ONLY valid JSON:

{
  "tasks": [
    "Task 1",
    "Task 2",
    "Task 3",
    "Task 4",
    "Task 5"
  ]
}
"""

    response = generate_text(prompt)

    cleaned = response.replace("```json", "").replace("```", "").strip()

    try:
        data = json.loads(cleaned)
    except Exception:
        return {
            "success": False,
            "error": "Invalid JSON from AI",
            "raw": cleaned
        }

    # delete old tasks
    db.query(DailyTask).filter(DailyTask.user_id == user_id).delete()

    # insert new tasks
    for i, task in enumerate(data["tasks"], start=1):
        db.add(
            DailyTask(
                user_id=user_id,
                task=task,
                status=False,
                day=i
            )
        )

    db.commit()

    return {
        "success": True,
        "tasks": data["tasks"]
    }