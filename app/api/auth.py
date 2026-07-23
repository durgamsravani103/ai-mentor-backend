import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import jwt

from app.database import get_db
from app.models.user import User
from app.models.onboarding import Onboarding
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    ProfileUpdateRequest
)

from app.core.auth import create_access_token, SECRET_KEY, ALGORITHM
from app.core.dependencies import security
from app.core.security import (
    hash_password,
    verify_password
)

router = APIRouter()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except Exception:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    new_user = User(
        username=data.username,
        password=hash_password(data.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully"
    }


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if user and verify_password(data.password, user.password):
        token = create_access_token({"sub": user.username})
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": "1 Hour",
            "user_id": user.id
        }

    raise HTTPException(
        status_code=401,
        detail="Invalid username or password"
    )


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    onboarding = db.query(Onboarding).filter(Onboarding.user_id == user.id).first()
    
    skills_list = []
    if onboarding and onboarding.skills:
        try:
            skills_list = json.loads(onboarding.skills)
        except Exception:
            # Fallback if saved as comma-separated string
            skills_list = [s.strip() for s in onboarding.skills.split(",") if s.strip()]

    return {
        "user_id": user.id,
        "username": user.username,
        "name": user.name or "",
        "email": user.email or "",
        "college": onboarding.college if onboarding else "",
        "degree": onboarding.degree if onboarding else "",
        "branch": onboarding.branch if onboarding else "",
        "year": onboarding.year if onboarding else None,
        "cgpa": onboarding.cgpa if onboarding else None,
        "skills": skills_list,
        "target_role": onboarding.target_role if onboarding else ""
    }


@router.put("/profile")
def update_profile(
    data: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Update user basic details
    if data.name is not None:
        user.name = data.name
    if data.email is not None:
        user.email = data.email
    
    # Update onboarding profile details
    onboarding = db.query(Onboarding).filter(Onboarding.user_id == user.id).first()
    if not onboarding:
        onboarding = Onboarding(user_id=user.id)
        db.add(onboarding)
    
    if data.college is not None:
        onboarding.college = data.college
    if data.degree is not None:
        onboarding.degree = data.degree
    if data.branch is not None:
        onboarding.branch = data.branch
    if data.year is not None:
        onboarding.year = data.year
    if data.cgpa is not None:
        onboarding.cgpa = data.cgpa
    if data.skills is not None:
        onboarding.skills = json.dumps(data.skills)
    if data.target_role is not None:
        onboarding.target_role = data.target_role
        
    db.commit()
    db.refresh(user)
    
    return {
        "success": True,
        "message": "Profile updated successfully"
    }