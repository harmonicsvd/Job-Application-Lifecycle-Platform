from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.auth import get_current_user
from app.utils.encryption import encrypt_key

router = APIRouter(prefix="/api/user", tags=["user"])

@router.get("/has-groq-key")
def has_groq_key(current_user: User = Depends(get_current_user)):
    """Check if user has configured their Groq API key"""
    return {"has_key": bool(current_user.encrypted_groq_key)}

@router.put("/groq-key")
def update_groq_key(
    key_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Save or update user's encrypted Groq API key"""
    if "groq_key" not in key_data or not key_data["groq_key"]:
        raise HTTPException(status_code=400, detail="groq_key is required")
    
    encrypted = encrypt_key(key_data["groq_key"])
    current_user.encrypted_groq_key = encrypted
    db.commit()
    
    return {"message": "Groq API key updated successfully"}