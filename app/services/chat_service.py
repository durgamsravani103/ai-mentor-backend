import json
import os
from dotenv import load_dotenv
from google.genai import Client
from sqlalchemy.orm import Session

from app.models.onboarding import Onboarding
from app.models.resume import Resume
from app.models.roadmap import Roadmap
from app.models.daily_task import DailyTask
from app.models.chat import ChatMessage

load_dotenv()

client = Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def generate_career_chat_response(db: Session, user_id: int, message: str):
    # 1. Fetch user onboarding data
    onboarding = db.query(Onboarding).filter(Onboarding.user_id == user_id).first()

    # 2. Fetch latest resume
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == user_id)
        .order_by(Resume.id.desc())
        .first()
    )

    # 3. Fetch latest roadmap
    roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.user_id == user_id)
        .order_by(Roadmap.id.desc())
        .first()
    )

    # 4. Fetch daily tasks
    tasks = db.query(DailyTask).filter(DailyTask.user_id == user_id).all()

    # 5. Fetch past chat history (latest 15 messages for context)
    chat_history = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.timestamp.desc())
        .limit(15)
        .all()
    )
    # Reverse so they are chronological
    chat_history.reverse()

    # Formulate profile and status context
    target_role = onboarding.target_role if onboarding else (resume.career_recommendation if resume else "Software Developer")

    skills_found = []
    if resume and resume.skills_found:
        try:
            skills_found = json.loads(resume.skills_found)
        except Exception:
            skills_found = [s.strip() for s in resume.skills_found.split(",") if s.strip()]

    missing_skills = []
    if resume and resume.missing_skills:
        try:
            missing_skills = json.loads(resume.missing_skills)
        except Exception:
            missing_skills = [s.strip() for s in resume.missing_skills.split(",") if s.strip()]

    roadmap_content = roadmap.roadmap_content[:1500] if roadmap else "No roadmap generated yet."

    tasks_status = []
    for t in tasks:
        status_str = "Completed" if t.status else "Pending"
        tasks_status.append(f"- Day {t.day}: {t.task} ({status_str})")
    tasks_summary = "\n".join(tasks_status) if tasks_status else "No tasks checklist available."

    # Build System Prompt
    system_prompt = f"""You are a friendly, highly experienced Career Placement Mentor.
You help students build technical skills, improve their resumes, build target projects, and prepare for job interviews.

Here is the student's background context:
- Target Job Role: {target_role}
- Resume Score: {resume.resume_score if resume else 'N/A'}/100
- Skills Found: {', '.join(skills_found) if skills_found else 'None'}
- Recommended Missing Skills to Learn: {', '.join(missing_skills) if missing_skills else 'None'}
- Active Career Roadmap Summary:
{roadmap_content}
- Today's Checklist Tasks:
{tasks_summary}

Mentor Behavior Rules:
1. Constantly tailor your responses to their target role: {target_role} and missing skills: {', '.join(missing_skills)}.
2. Suggest relevant hands-on projects, study guides, and interview prep questions when requested.
3. Be friendly, encouraging, and motivational.
4. Keep your answers concise, structured (using clean markdown bullet points), and avoid unnecessary introductory or concluding filler sentences.
5. If the user asks general questions, tie it back to how they can apply it in their search for the target role.
"""

    # Build prompt with history
    conversation_log = ""
    for msg in chat_history:
        sender_label = "Student" if msg.sender == "user" else "Mentor"
        conversation_log += f"{sender_label}: {msg.message}\n"

    full_prompt = f"""{system_prompt}

Here is the conversation log:
{conversation_log}
Mentor:"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt
        )
        return response.text.strip()
    except Exception as e:
        return f"Career Mentor AI is currently busy. Please try again in a few seconds. (Error: {str(e)})"