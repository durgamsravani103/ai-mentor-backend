from app.ai.gemini_client import generate_text
import json


def clean_json(text: str):
    text = text.strip()

    if text.startswith("```json"):
        text = text.replace("```json", "").replace("```", "").strip()

    return json.loads(text)


# ===========================
# Generate First Question
# ===========================

def generate_first_question(resume_text: str):

    prompt = f"""
You are a Senior Technical Interviewer.

Candidate Resume:

{resume_text}

Ask ONLY ONE interview question.

Return ONLY JSON.

{{
    "question":""
}}
"""

    try:

        response = generate_text(prompt)

        data = clean_json(response)

        return {
            "success": True,
            "question": data["question"]
        }

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }


# ===========================
# Evaluate Answer + Next Question
# ===========================

def evaluate_answer(resume_text, question, answer):

    prompt = f"""
You are an experienced interviewer.

Candidate Resume:

{resume_text}

Current Question:

{question}

Candidate Answer:

{answer}

1. Evaluate the answer.
2. Give score out of 10.
3. Give feedback.
4. Mention strengths.
5. Mention improvements.
6. Ask ONLY ONE next interview question.

Return ONLY JSON.

{{
    "score":8,
    "feedback":"",
    "strengths":[
        ""
    ],
    "improvements":[
        ""
    ],
    "next_question":""
}}
"""

    try:

        response = generate_text(prompt)

        data = clean_json(response)

        return {
            "success": True,
            "score": data["score"],
            "feedback": data["feedback"],
            "strengths": data["strengths"],
            "improvements": data["improvements"],
            "next_question": data["next_question"]
        }

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }