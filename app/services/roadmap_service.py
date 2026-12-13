
from google.genai import Client
from dotenv import load_dotenv
import os

load_dotenv()

client = Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def generate_roadmap(resume_text: str):

    prompt = f"""
You are an expert AI Career and Placement Mentor.

Analyze the student's resume and create a personalized
30-DAY CAREER ROADMAP.

STUDENT RESUME:
{resume_text}

Include:

1. Current Skill Level
2. Skills Found in Resume
3. Missing Skills
4. Skills to Learn
5. Placement Readiness
6. Career Suggestions
7. Recommended Projects
8. Interview Preparation

30-DAY ROADMAP STRUCTURE:

MONTH 1: DAY 1 TO DAY 30

For EVERY DAY, provide:

- Day number
- Topic to learn
- Learning objectives
- Practical coding task
- Expected outcome

IMPORTANT RULES:

1. Generate exactly 30 days.
2. Base the roadmap on the uploaded resume.
3. Prioritize missing skills.
4. Consider the student's target career role.
5. Include practical coding exercises.
6. Include project development.
7. Avoid repeating tasks.
8. Arrange topics from beginner to advanced.
9. Include interview preparation.
10. Do not introduce unrelated technologies.

Return the complete roadmap in clear Markdown format.
Do not skip any day from Day 1 to Day 30.
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        if not response.text:
            raise ValueError("Empty roadmap response from AI")

        return response.text

    except Exception as e:
        raise Exception(f"Roadmap generation failed: {str(e)}")
