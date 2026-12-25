from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import JobApplication, JobStatus, ProcessedEmail
from app.schemas import JobApplicationCreate, JobApplicationUpdate, JobApplicationResponse
from app.auth import get_current_user
from app.models import User


router = APIRouter(prefix="/api/jobs", tags=["jobs"])

@router.post("/", response_model=JobApplicationResponse)
def create_job(job: JobApplicationCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db_job = JobApplication(**job.model_dump(), user_id=current_user.id)
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job

@router.get("/", response_model=List[JobApplicationResponse])
@router.get("", response_model=List[JobApplicationResponse])
def get_jobs(current_user: User = Depends(get_current_user), skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(JobApplication).filter(JobApplication.user_id == current_user.id).order_by(JobApplication.application_date.desc())
    if limit > 0:
        query = query.offset(skip).limit(limit)
    jobs = query.all()
    return jobs

@router.get("/sync-status")
def get_sync_status(current_user: User = Depends(get_current_user)):
    """Get the current sync status"""
    from app.scheduler import get_sync_status
    from fastapi.responses import JSONResponse
    return JSONResponse(
        content=get_sync_status(),
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Credentials": "true"
        }
    )

from sqlalchemy import func


@router.get("/stats")
def get_job_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get total job count and per-status counts (unaffected by list pagination)"""
    rows = db.query(
        JobApplication.status,
        func.count(JobApplication.id)
    ).filter(
        JobApplication.user_id == current_user.id
    ).group_by(JobApplication.status).all()

    stats = {"total": 0, "Applied": 0, "Interviewing": 0, "Offer": 0, "Rejected": 0, "Withdrawn": 0}
    for status, count in rows:
        stats["total"] += count
        stats[status.value if isinstance(status, JobStatus) else status] = count
    return stats


@router.get("/{job_id}", response_model=JobApplicationResponse)
def get_job(job_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(JobApplication).filter(
        JobApplication.id == job_id,
        JobApplication.user_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.patch("/{job_id}", response_model=JobApplicationResponse)
def update_job(job_id: int, job_update: JobApplicationUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(JobApplication).filter(
        JobApplication.id == job_id,
        JobApplication.user_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    update_data = job_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(job, field, value)
    
    db.commit()
    db.refresh(job)
    return job

@router.delete("/{job_id}")
def delete_job(job_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(JobApplication).filter(
        JobApplication.id == job_id,
        JobApplication.user_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    # Clear the processed_emails marker too, so the next sync re-analyzes
    # this email instead of skipping it as "already processed" forever.
    if job.gmail_message_id:
        db.query(ProcessedEmail).filter(
            ProcessedEmail.user_id == current_user.id,
            ProcessedEmail.gmail_message_id == job.gmail_message_id
        ).delete(synchronize_session=False)
    db.delete(job)
    db.commit()
    return {"message": "Job deleted successfully"}


