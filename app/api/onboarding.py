import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.onboarding import OnboardingRequest
from app.models.onboarding import Onboarding
from app.models.user import User
from app.api.auth import get_current_user

router = APIRouter()

@router.post("/")
def save_onboarding(
    data: OnboardingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Check if onboarding already exists
    onboarding = db.query(Onboarding).filter(Onboarding.user_id == current_user.id).first()
    
    if not onboarding:
        onboarding = Onboarding(user_id=current_user.id)
        db.add(onboarding)
        
    onboarding.full_name = data.full_name
    onboarding.college = data.college
    onboarding.degree = data.degree
    onboarding.branch = data.branch
    onboarding.year = data.year
    onboarding.cgpa = data.cgpa
    onboarding.skills = json.dumps(data.skills)
    onboarding.target_role = data.target_role
    
    # Also update user's name if they set it
    if data.full_name and not current_user.name:
        current_user.name = data.full_name
        
    db.commit()
    
    return {
        "success": True,
        "message": "Onboarding Saved Successfully",
        "full_name": data.full_name,
        "college": data.college,
        "degree": data.degree,
        "branch": data.branch,
        "year": data.year,
        "cgpa": data.cgpa,
        "skills": data.skills,
        "target_role": data.target_role
    }