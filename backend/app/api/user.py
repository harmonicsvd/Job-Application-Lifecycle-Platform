from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, JobApplication, GmailToken
from app.auth import get_current_user
from app.utils.encryption import encrypt_key, decrypt_key

router = APIRouter(prefix="/api/user", tags=["user"])

@router.get("/has-groq-key")
def has_groq_key(current_user: User = Depends(get_current_user)):
    """Check if user has configured their Groq API key"""
    if current_user.encrypted_groq_key:
        decrypted = decrypt_key(current_user.encrypted_groq_key)
        return {
            "has_key": True,
            "key_preview": f"{decrypted[:10]}..."  # First 10 chars for verification
        }
    return {"has_key": False, "key_preview": None}

@router.put("/groq-key")
def update_groq_key(
    key_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Save or update user's encrypted Groq API key"""
    if "groq_key" not in key_data or not key_data["groq_key"]:
        raise HTTPException(status_code=400, detail="groq_key is required")

    print(f"[User API] Updating Groq key for user_id={current_user.id}")
    print(f"[User API] New key starts with: {key_data['groq_key'][:10]}...")

    encrypted = encrypt_key(key_data["groq_key"])
    current_user.encrypted_groq_key = encrypted
    db.commit()

    print(f"[User API] Key saved successfully to database")

    return {"message": "Groq API key updated successfully"}

@router.delete("/delete-account")
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete user account and all associated data"""
    try:
        # Delete all job applications for this user
        db.query(JobApplication).filter(JobApplication.user_id == current_user.id).delete()
        
        # Delete Gmail tokens for this user
        db.query(GmailToken).filter(GmailToken.user_id == current_user.id).delete()
        
        # Delete the user
        db.delete(current_user)
        db.commit()
        
        return {"message": "Account deleted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete account: {str(e)}")