from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.resume import Resume
from app.models.roadmap import Roadmap
from app.services.roadmap_service import generate_roadmap
from app.services.daily_task_service import generate_daily_tasks

import fitz
import os
import json

from dotenv import load_dotenv
from google.genai import Client

load_dotenv()

client = Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

router = APIRouter(
    prefix="/resume",
    tags=["Resume Analysis"]
)


@router.post("/analyze")
async def analyze_resume(
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload PDF resume only"
        )

    try:

        pdf_bytes = await file.read()

        doc = fitz.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        resume_text = ""

        for page in doc:
            resume_text += page.get_text()

        prompt = f"""
You are an Expert Resume Reviewer and Career Mentor.

Analyze the following resume.

Resume:

{resume_text}

Return ONLY valid JSON.

{{
    "resume_score": 0,
    "skills_found": [],
    "missing_skills": [],
    "strengths": [],
    "improvements": [],
    "career_recommendation": "",
    "placement_readiness": ""
}}

Rules:
- Resume score should be 0-100
- Identify technical skills
- Identify missing skills
- Give career recommendation
- Give placement readiness percentage
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        result = response.text.strip()

        result = result.replace("```json", "")
        result = result.replace("```", "")
        result = result.strip()

        try:
            analysis = json.loads(result)

        except Exception:

            return {
                "success": False,
                "message": "Gemini returned invalid JSON",
                "raw_response": result
            }

        resume = Resume(
            user_id=user_id,
            filename=file.filename,
            resume_score=analysis.get("resume_score", 0),
            skills_found=json.dumps(
                analysis.get("skills_found", [])
            ),
            missing_skills=json.dumps(
                analysis.get("missing_skills", [])
            ),
            strengths=json.dumps(
                analysis.get("strengths", [])
            ),
            improvements=json.dumps(
                analysis.get("improvements", [])
            ),
            career_recommendation=analysis.get(
                "career_recommendation",
                ""
            ),
            placement_readiness=analysis.get(
                "placement_readiness",
                ""
            )
        )

        db.add(resume)
        db.commit()
        db.refresh(resume)

        return {
            "success": True,
            "user_id": user_id,
            "resume_id": resume.id,
            "filename": file.filename,
            "analysis": analysis
        }

    except Exception as e:

        print("========== RESUME ERROR ==========")
        print(type(e))
        print(e)

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.post("/re-analyze")
async def re_analyze_resume(
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload PDF resume only"
        )

    # 1. Fetch previous resume
    previous_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user_id)
        .order_by(Resume.id.desc())
        .first()
    )

    try:
        # 2. Extract new resume text
        pdf_bytes = await file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        resume_text = ""
        for page in doc:
            resume_text += page.get_text()

        # 3. Analyze new resume
        prompt = f"""
You are an Expert Resume Reviewer and Career Mentor.

Analyze the following resume.

Resume:

{resume_text}

Return ONLY valid JSON.

{{
    "resume_score": 0,
    "skills_found": [],
    "missing_skills": [],
    "strengths": [],
    "improvements": [],
    "career_recommendation": "",
    "placement_readiness": ""
}}

Rules:
- Resume score should be 0-100
- Identify technical skills
- Identify missing skills
- Give career recommendation
- Give placement readiness percentage
"""
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        result = response.text.strip()
        result = result.replace("```json", "").replace("```", "").strip()

        try:
            analysis = json.loads(result)
        except Exception:
            return {
                "success": False,
                "message": "Gemini returned invalid JSON",
                "raw_response": result
            }

        # 4. Save new resume
        new_resume = Resume(
            user_id=user_id,
            filename=file.filename,
            resume_score=analysis.get("resume_score", 0),
            skills_found=json.dumps(analysis.get("skills_found", [])),
            missing_skills=json.dumps(analysis.get("missing_skills", [])),
            strengths=json.dumps(analysis.get("strengths", [])),
            improvements=json.dumps(analysis.get("improvements", [])),
            career_recommendation=analysis.get("career_recommendation", ""),
            placement_readiness=str(analysis.get("placement_readiness", ""))
        )
        db.add(new_resume)
        db.commit()
        db.refresh(new_resume)

        # 5. Generate comparison if previous resume exists
        comparison = ""
        if previous_resume:
            try:
                prev_skills = json.loads(previous_resume.skills_found) if previous_resume.skills_found else []
            except Exception:
                prev_skills = []
            new_skills = analysis.get("skills_found", [])
            
            comparison_prompt = f"""
You are an AI Career Mentor. Compare the student's new resume with their previous resume.
Previous Score: {previous_resume.resume_score}
New Score: {new_resume.resume_score}
Previous Skills: {prev_skills}
New Skills: {new_skills}

Explain:
1. Score change (improved, declined, or stayed same).
2. New skills detected.
3. Keep it to a friendly, encouraging paragraph of 3-4 sentences.
"""
            comp_res = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=comparison_prompt
            )
            comparison = comp_res.text.strip()
        else:
            comparison = "This is your first resume analysis. Resume uploaded and analyzed successfully!"

        # 6. Regenerate roadmap
        resume_summary_text = f"""
Resume Score: {new_resume.resume_score}
Skills Found: {analysis.get("skills_found", [])}
Missing Skills: {analysis.get("missing_skills", [])}
Strengths: {analysis.get("strengths", [])}
Improvements: {analysis.get("improvements", [])}
Career Recommendation: {new_resume.career_recommendation}
Placement Readiness: {new_resume.placement_readiness}
"""
        roadmap_text = generate_roadmap(resume_summary_text)
        roadmap = Roadmap(
            user_id=user_id,
            filename=file.filename,
            resume_summary=resume_summary_text[:1000],
            missing_skills=json.dumps(analysis.get("missing_skills", [])),
            roadmap_content=roadmap_text
        )
        db.add(roadmap)
        db.commit()
        db.refresh(roadmap)

        # 7. Regenerate daily tasks
        generate_daily_tasks(db, user_id, roadmap_text)

        return {
            "success": True,
            "user_id": user_id,
            "resume_id": new_resume.id,
            "filename": file.filename,
            "previous_score": previous_resume.resume_score if previous_resume else None,
            "new_score": new_resume.resume_score,
            "comparison": comparison,
            "analysis": analysis
        }

    except Exception as e:
        print("========== RE-ANALYZE ERROR ==========")
        print(e)
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )