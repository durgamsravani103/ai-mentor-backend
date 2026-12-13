
import json
import os
import time

from dotenv import load_dotenv
from google.genai import Client
from sqlalchemy.orm import Session

from app.models.onboarding import Onboarding
from app.models.resume import Resume
from app.models.roadmap import Roadmap
from app.models.daily_task import DailyTask
from app.models.chat import ChatMessage

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

client = Client(api_key=api_key) if api_key else None


def generate_career_chat_response(
    db: Session,
    user_id: int,
    message: str
):
    if not client:
        return "Gemini API key is not configured. Please check the backend environment variables."

    # 1. Fetch onboarding data
    onboarding = (
        db.query(Onboarding)
        .filter(Onboarding.user_id == user_id)
        .first()
    )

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
    tasks = (
        db.query(DailyTask)
        .filter(DailyTask.user_id == user_id)
        .all()
    )

    # 5. Fetch previous chat history
    chat_history = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.timestamp.desc())
        .limit(15)
        .all()
    )

    chat_history.reverse()

    # 6. Student information
    student_name = (
        onboarding.full_name
        if onboarding and onboarding.full_name
        else "Student"
    )

    target_role = (
        onboarding.target_role
        if onboarding and onboarding.target_role
        else (
            resume.career_recommendation
            if resume and resume.career_recommendation
            else "Software Developer"
        )
    )

    # 7. Resume skills
    skills_found = []

    if resume and resume.skills_found:
        try:
            skills_found = json.loads(resume.skills_found)
        except Exception:
            skills_found = [
                skill.strip()
                for skill in resume.skills_found.split(",")
                if skill.strip()
            ]

    missing_skills = []

    if resume and resume.missing_skills:
        try:
            missing_skills = json.loads(resume.missing_skills)
        except Exception:
            missing_skills = [
                skill.strip()
                for skill in resume.missing_skills.split(",")
                if skill.strip()
            ]

    # 8. Roadmap information
    roadmap_content = (
        roadmap.roadmap_content[:1000]
        if roadmap and roadmap.roadmap_content
        else "No roadmap generated yet."
    )

    progress_val = (
        roadmap.progress_percentage
        if roadmap and roadmap.progress_percentage is not None
        else 0
    )

    # 9. Daily task progress
    total_tasks = len(tasks)

    completed_tasks_count = sum(
        1 for task in tasks if task.status
    )

    completed_tasks_str = (
        f"{completed_tasks_count}/{total_tasks}"
    )

    # 10. Resume score
    resume_score_val = (
        resume.resume_score
        if resume and resume.resume_score is not None
        else "Not analyzed yet"
    )

    # 11. AI system prompt
    system_prompt = f"""
You are an AI Career Mentor Assistant inside an AI Placement Mentor application.

Your role:
Help students prepare for software engineering jobs, improve skills,
analyze career progress, and guide them like a personal placement mentor.

Your responsibilities:

1. Career Guidance:
- Understand the student's target role and career goals.
- Provide personalized career advice.
- Suggest technologies and learning paths.

2. Resume Support:
- Explain resume strengths and weaknesses.
- Suggest improvements.
- Use available resume analysis information.

3. Roadmap Assistance:
- Explain the student's roadmap.
- Suggest next steps.
- Recommend missing skills.

4. Interview Preparation:
- Generate interview questions based on the student's resume and skills.
- Evaluate answers and provide feedback.
- Help with technical and HR interviews.

5. Daily Learning:
- Suggest coding practice.
- Explain programming concepts.
- Help debug programming errors.
- Recommend useful projects.

Conversation rules:
- Answer the student's actual question.
- Do not force predefined questions.
- Do not give unrelated suggestions.
- Be professional and positive.
- Explain concepts in simple language.
- Give practical examples when useful.
- Personalize answers using available student information.
- If information is missing, ask a relevant question.
- Never invent student progress or resume details.

Response format:
1. Clear answer.
2. Practical steps or examples when useful.
3. Improvement suggestions when applicable.

Student Information:

Name: {student_name}

Target Role: {target_role}

Skills: {', '.join(skills_found) if skills_found else 'Not available'}

Missing Skills: {', '.join(missing_skills) if missing_skills else 'Not available'}

Resume Score: {resume_score_val}

Completed Tasks: {completed_tasks_str}

Roadmap Progress: {progress_val}%

Roadmap:
{roadmap_content}
"""

    # 12. Conversation history
    conversation_log = ""

    for chat in chat_history:
        sender = (
            "Student"
            if chat.sender == "user"
            else "Mentor"
        )

        conversation_log += (
            f"{sender}: {chat.message}\n"
        )

    # 13. Complete prompt
    full_prompt = f"""
{system_prompt}

Previous Conversation:
{conversation_log}

Student's Current Question:
{message}

Mentor:
"""

    # 14. Gemini API with retry
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=full_prompt
            )

            if response and response.text:
                return response.text.strip()

            return "I could not generate a response. Please try asking again."

        except Exception as error:
            error_message = str(error)

            print(
                f"Gemini API attempt {attempt + 1} failed: {error_message}"
            )

            # Retry temporary server or rate-limit errors
            if (
                "503" in error_message
                or "UNAVAILABLE" in error_message
                or "429" in error_message
                or "RESOURCE_EXHAUSTED" in error_message
                or "500" in error_message
            ):
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue

            return (
                "Career Mentor AI is currently unavailable. "
                "Please try again after some time."
            )

    return "Career Mentor AI is temporarily busy. Please try again."
