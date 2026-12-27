from sqlalchemy import Column, Integer, String, DateTime, Text, Enum as SQLEnum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum
from sqlalchemy import Boolean

class JobStatus(str, enum.Enum):
    APPLIED = "Applied"
    INTERVIEWING = "Interviewing"
    OFFER = "Offer"
    REJECTED = "Rejected"
    WITHDRAWN = "Withdrawn"

class JobApplication(Base):
    __tablename__ = "job_applications"
    __table_args__ = (
        # Idempotency guard: one application row per Gmail message per user.
        # NULLs are allowed (manually created rows may lack a message id).
        UniqueConstraint('user_id', 'gmail_message_id', name='uq_jobapp_user_msg'),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    gmail_message_id = Column(String(255), nullable=True, index=True)  # Track Gmail message ID
    company = Column(String, nullable=False)
    role = Column(String, nullable=False)
    status = Column(SQLEnum(JobStatus), default=JobStatus.APPLIED, nullable=False)
    application_date = Column(DateTime, nullable=True)
    email_subject = Column(Text)
    email_sender = Column(String)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationship to User
    user = relationship("User", backref="job_applications")

    def __repr__(self):
        return f"<JobApplication {self.company} - {self.role}>"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    google_id = Column(String(255), unique=True, nullable=True)
    name = Column(String(255), nullable=True)
    picture = Column(Text, nullable=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    encrypted_groq_key = Column(String, nullable=True) 

    def __repr__(self):
        return f"<User {self.email}>"

class GmailToken(Base):
    __tablename__ = "gmail_tokens"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)  # Will add ForeignKey relationship later
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=False)
    encrypted_access_token = Column(Text, nullable=True)
    encrypted_refresh_token = Column(Text, nullable=True)
    token_uri = Column(String(255), nullable=False)
    client_id = Column(String(255), nullable=False)
    client_secret = Column(String(255), nullable=False)
    scopes = Column(Text, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<GmailToken for user_id={self.user_id}>"


class ProcessedEmail(Base):
    """Tracks every Gmail message ID that has been analyzed by the LLM,
    regardless of outcome (job-related or not). Prevents re-analyzing
    the same emails on every sync."""
    __tablename__ = "processed_emails"
    __table_args__ = (
        UniqueConstraint('user_id', 'gmail_message_id', name='uq_processed_email_user_msg'),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    gmail_message_id = Column(String(255), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<ProcessedEmail user_id={self.user_id} msg={self.gmail_message_id}>"


class AccessRequest(Base):
    __tablename__ = "access_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    status = Column(String(50), default="pending")  # pending, approved, rejected
    created_at = Column(DateTime(timezone=True), server_default=func.now())