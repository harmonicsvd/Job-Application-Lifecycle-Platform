from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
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
import socket


# Local dev workaround: some networks have broken IPv6 routing, which makes
# googleapiclient hang on connect. FORCE_IPV4=1 drops IPv6 addresses.
if os.getenv("FORCE_IPV4"):
    _orig_getaddrinfo = socket.getaddrinfo

    def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)

    socket.getaddrinfo = _ipv4_only_getaddrinfo


# Create database tables
Base.metadata.create_all(bind=engine)

# Start the scheduler
start_scheduler()

app = FastAPI(title="Job Application Tracker")

# Add SessionMiddleware for OAuth
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY"))

# CORS configuration - allow specific origins with credentials
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://sniff-testing.up.railway.app",
        "https://backend-sniff-testing.up.railway.app",
        "https://sniff.up.railway.app",
        "http://localhost:5173",
        "http://localhost:5174"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Additional middleware to ensure CORS headers are always present
class CORSMiddlewareForce(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        # Always add CORS headers to ensure browser accepts the response
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Methods"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "*"
        return response

app.add_middleware(CORSMiddlewareForce)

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