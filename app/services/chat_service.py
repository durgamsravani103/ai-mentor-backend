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
    student_name = onboarding.full_name if (onboarding and onboarding.full_name) else "Student"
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

    roadmap_content = roadmap.roadmap_content[:1000] if roadmap else "No roadmap generated yet."
    
    total_tasks = len(tasks)
    completed_tasks_count = sum(1 for t in tasks if t.status)
    completed_tasks_str = f"{completed_tasks_count}/{total_tasks}"
    progress_val = roadmap.progress_percentage if roadmap else 0
    resume_score_val = resume.resume_score if resume else "N/A"

    # Build System Prompt to match user specifications exactly
    system_prompt = f"""You are an AI Career Mentor Assistant inside an AI Placement Mentor application.

Your role:
Help students prepare for software engineering jobs, improve skills, analyze career progress, and guide them like a personal placement mentor.

Project Context:
This application has features:
- Resume Analysis
- AI Roadmap Generation
- Daily Tasks
- Mock Interviews
- Skill Improvement Tracking
- Placement Preparation

Your Responsibilities:

1. Career Guidance:
- Understand the student's target role, skills, education background, and career goals.
- Provide personalized advice based on their profile.
- Suggest technologies and learning paths required for their target job.

2. Resume Support:
- If resume analysis data is available, use it.
- Explain resume strengths and weaknesses.
- Suggest improvements to increase interview chances.

3. Roadmap Assistance:
- Explain the student's AI-generated roadmap.
- Suggest next steps based on progress.
- Recommend missing skills.

4. Interview Preparation:
- Help students prepare for technical and HR interviews.
- Generate questions based on their resume, skills, and target role.
- Evaluate answers and provide improvement feedback.

5. Daily Learning Support:
- Give coding practice suggestions.
- Explain programming concepts.
- Help debug errors.
- Recommend projects and resources.

Conversation Rules:
- Always answer professionally and positively.
- Act like a senior software engineer and placement mentor.
- Give practical industry-level advice.
- Avoid generic answers.
- Personalize responses using available student data.
- If required information is missing, ask relevant questions.
- Keep explanations simple for students.

Response Format:
For every response:
1. Give a clear answer.
2. Provide actionable steps.
3. Mention improvement suggestions if applicable.

Student Information:
Name: {student_name}
Target Role: {target_role}
Skills: {', '.join(skills_found) if skills_found else 'None'} (Missing Skills to learn: {', '.join(missing_skills) if missing_skills else 'None'})
Resume Score: {resume_score_val}
Completed Tasks: {completed_tasks_str}
Roadmap Progress: {progress_val}%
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