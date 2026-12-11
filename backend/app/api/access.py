from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from app.database import get_db
from app.models import User, AccessRequest
from app.auth import get_current_user
from app.utils.email import send_approval_email

router = APIRouter(prefix="/api/access", tags=["access"])

class AccessRequestCreate(BaseModel):
    name: str
    email: EmailStr

class AccessRequestResponse(BaseModel):
    id: int
    name: str
    email: str
    status: str
    created_at: str

@router.post("/request-access", response_model=AccessRequestResponse)
async def request_access(request: AccessRequestCreate, db: Session = Depends(get_db)):
    # Check if email already has a pending request
    existing = db.query(AccessRequest).filter(
        AccessRequest.email == request.email,
        AccessRequest.status == "pending"
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending request")
    
    # Create new request
    new_request = AccessRequest(
        name=request.name,
        email=request.email,
        status="pending"
    )
    
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    
    return AccessRequestResponse(
        id=new_request.id,
        name=new_request.name,
        email=new_request.email,
        status=new_request.status,
        created_at=new_request.created_at.isoformat()
    )

@router.get("/requests")
def get_all_requests(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all access requests (admin only)"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    requests = db.query(AccessRequest).order_by(AccessRequest.created_at.desc()).all()
    return requests

@router.patch("/requests/{request_id}")
def update_request_status(
    request_id: int,
    status_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update access request status (admin only)"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    request = db.query(AccessRequest).filter(AccessRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    new_status = status_data.get("status")
    if new_status not in ["pending", "approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    if new_status == "approved":
        # Send approval email
        send_approval_email(request.email, request.name)
    
    request.status = new_status
    db.commit()
    db.refresh(request)
    
    return request