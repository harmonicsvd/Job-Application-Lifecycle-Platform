from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from app.database import engine, Base
from app.api.jobs import router
from app.api.ai import router as ai_router
from app.api.gmail import router as gmail_router
from app.api.auth import router as auth_router
from app.api.user import router as user_router 
from app.api.access import router as access_router
from fastapi.middleware.cors import CORSMiddleware
from app.scheduler import start_scheduler
import os


# Create database tables
Base.metadata.create_all(bind=engine)

# Start the scheduler
start_scheduler()

app = FastAPI(title="Job Application Tracker")

# Add SessionMiddleware for OAuth
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY"))

# CORS configuration - allow multiple origins from environment variable
frontend_origins = os.getenv("FRONTEND_URL", "http://localhost:5173").split(",")
# Add Railway testing URLs if not already present
allowed_origins = list(set(frontend_origins + [
    "https://sniff-testing.up.railway.app",
    "https://backend-sniff-testing.up.railway.app",
    "https://sniff.up.railway.app",
    "https://backend-sniff.up.railway.app",
    "http://localhost:5173",
    "http://localhost:5174"
]))
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router)
app.include_router(ai_router)
app.include_router(gmail_router)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(access_router)

@app.get("/")
def root():
    return {"message": "Job Application Tracker API", "docs": "/docs"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}