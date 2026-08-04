from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine

from app.api.auth import router as auth_router
from app.api.onboarding import router as onboarding_router
from app.api.chat import router as chat_router
from app.api.resume import router as resume_router
from app.api.interview import router as interview_router
from app.api.roadmap import router as roadmap_router
from app.api.dashboard import router as dashboard_router
from app.api.daily_task import router as daily_task_router
from app.api.analytics import router as analytics_router
from app.api.notifications import router as notifications_router


Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="AI Mentor",
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        # Netlify production frontend
        "https://peppy-salamander-428568.netlify.app",

        # Local frontend
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",

        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():
    return {
        "message": "AI Mentor Backend Running Successfully 🚀"
    }


# ============================================================
# ROUTERS
# ============================================================

app.include_router(
    auth_router,
    prefix="/api/auth"
)

app.include_router(
    onboarding_router,
    prefix="/api/onboarding"
)

app.include_router(
    chat_router,
    prefix="/api/chat"
)

app.include_router(
    resume_router,
    prefix="/api/resume"
)

# IMPORTANT
app.include_router(
    interview_router,
    prefix="/api"
)

app.include_router(
    roadmap_router,
    prefix="/api/roadmap"
)

app.include_router(
    dashboard_router,
    prefix="/api/dashboard"
)

app.include_router(
    daily_task_router,
    prefix="/api"
)

app.include_router(
    analytics_router,
    prefix="/api"
)

app.include_router(
    notifications_router,
    prefix="/api"
)