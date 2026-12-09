from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from app.database import get_db
from app.models import AccessRequest

router = APIRouter()

class AccessRequestCreate(BaseModel):
    name: str
    email: EmailStr
    reason: str = ""

class AccessRequestResponse(BaseModel):
    id: int
    name: str
    email: str
    reason: str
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
        reason=request.reason,
        status="pending"
    )
    
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    
    return AccessRequestResponse(
        id=new_request.id,
        name=new_request.name,
        email=new_request.email,
        reason=new_request.reason or "",
        status=new_request.status,
        created_at=new_request.created_at.isoformat()
    )