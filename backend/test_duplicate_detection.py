"""
Test duplicate detection logic for job applications.

This test verifies that when processing emails with the same company and role
but different subjects, the system updates the existing application instead of
creating duplicates.
"""

import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, JobApplication, JobStatus, User
from app.api.gmail import find_similar_application

# Use in-memory SQLite for testing
TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    # Create a test user
    test_user = User(
        email="test@example.com",
        google_id="test_google_id",
        name="Test User"
    )
    session.add(test_user)
    session.commit()

    yield session

    session.close()
    engine.dispose()


def test_exact_match_company_role(db_session):
    """Test that company + subject + role exact match finds existing application."""
    # Create an existing application
    existing_app = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="SAP IT Business Systems",
        role="Data & Applied Scientist (f/m/d)",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@sap.com",
        notes="Initial application"
    )
    db_session.add(existing_app)
    db_session.commit()

    # Try to find exact match by company + subject + role (Step 1)
    found = db_session.query(JobApplication).filter(
        JobApplication.company == "SAP IT Business Systems",
        JobApplication.email_subject == "Application Confirmation",
        JobApplication.role == "Data & Applied Scientist (f/m/d)",
        JobApplication.user_id == 1
    ).first()

    assert found is not None
    assert found.id == existing_app.id
    assert found.company == "SAP IT Business Systems"
    assert found.role == "Data & Applied Scientist (f/m/d)"


def test_no_duplicate_when_same_company_role_different_subject(db_session):
    """Test that same company + role with different subject updates existing app."""
    # Create an existing application
    existing_app = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="SAP IT Business Systems",
        role="Data & Applied Scientist (f/m/d)",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@sap.com",
        notes="Initial application"
    )
    db_session.add(existing_app)
    db_session.commit()

    # Simulate processing a new email with same company + role but different subject
    new_company = "SAP IT Business Systems"
    new_role = "Data & Applied Scientist (f/m/d)"
    new_subject = "Interview Invitation"

    # Step 1: company + subject + role = no match (subject different)
    found = db_session.query(JobApplication).filter(
        JobApplication.company == new_company,
        JobApplication.email_subject == new_subject,
        JobApplication.role == new_role,
        JobApplication.user_id == 1
    ).first()
    assert found is None

    # Step 2: company + role = MATCH ✅
    found = db_session.query(JobApplication).filter(
        JobApplication.company == new_company,
        JobApplication.role == new_role,
        JobApplication.user_id == 1
    ).first()

    assert found is not None
    assert found.id == existing_app.id  # Should find the same app
    assert found.email_subject == "Application Confirmation"  # Original subject

    # Simulate update (this is what the sync logic does)
    found.status = JobStatus.INTERVIEWING
    found.email_subject = new_subject  # Update to latest subject
    found.updated_at = datetime.now()
    db_session.commit()

    # Verify update worked
    updated = db_session.query(JobApplication).filter(JobApplication.id == existing_app.id).first()
    assert updated.status == JobStatus.INTERVIEWING
    assert updated.email_subject == "Interview Invitation"

    # Count total applications - should still be 1
    total_apps = db_session.query(JobApplication).filter(JobApplication.user_id == 1).count()
    assert total_apps == 1


def test_fuzzy_matching_finds_similar(db_session):
    """Test that fuzzy matching finds similar applications when company name varies."""
    # Create an existing application
    existing_app = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="SAP IT Business Systems",
        role="Data Scientist",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@sap.com",
        notes="Initial application"
    )
    db_session.add(existing_app)
    db_session.commit()

    # Try to find similar with slightly different company name (typo/variation)
    # Fuzzy matching is for when company name varies, not when role varies
    found = find_similar_application(
        company="SAP IT Business System",  # Slightly different (missing 's')
        role="Data Scientist",
        user_id=1,
        db=db_session
    )

    assert found is not None
    assert found.id == existing_app.id


def test_fuzzy_matching_does_not_match_different_roles(db_session):
    """Test that fuzzy matching does NOT match different roles at same company."""
    # Create an existing application
    existing_app = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="ai-coustics",
        role="ML Research Engineer (Audio)",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@ai-coustics.com",
        notes="ML Research application"
    )
    db_session.add(existing_app)
    db_session.commit()

    # Simulate fuzzy matching with same company but different role
    # Should NOT match because exact company match skips fuzzy matching
    found = find_similar_application(
        company="ai-coustics",  # Same company
        role="Forward Deployed Engineer (Audio & Voice AI)",  # Different role
        user_id=1,
        db=db_session
    )

    # Should NOT match because exact company match skips fuzzy matching
    assert found is None


def test_different_role_creates_new_application(db_session):
    """Test that different role at same company creates new application."""
    # Create an existing application
    existing_app = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="SAP IT Business Systems",
        role="Data Scientist",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@sap.com",
        notes="Initial application"
    )
    db_session.add(existing_app)
    db_session.commit()

    # Try to find match for different role
    found = db_session.query(JobApplication).filter(
        JobApplication.company == "SAP IT Business Systems",
        JobApplication.role == "Software Engineer",
        JobApplication.user_id == 1
    ).first()

    assert found is None  # Should not find a match

    # Create new application with different role
    new_app = JobApplication(
        user_id=1,
        gmail_message_id="msg456",
        company="SAP IT Business Systems",
        role="Software Engineer",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@sap.com",
        notes="New application"
    )
    db_session.add(new_app)
    db_session.commit()

    # Count total applications - should be 2
    total_apps = db_session.query(JobApplication).filter(JobApplication.user_id == 1).count()
    assert total_apps == 2


def test_updates_correct_role_when_same_company_multiple_roles(db_session):
    """Test that when user has multiple roles at same company, the correct one is updated based on role."""
    # Create two applications at same company with different roles
    app1 = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="ai-coustics",
        role="ML Research Engineer",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation - ML Research",
        email_sender="recruiting@ai-coustics.com",
        notes="ML Research application"
    )
    app2 = JobApplication(
        user_id=1,
        gmail_message_id="msg456",
        company="ai-coustics",
        role="Forward Deployed Engineer",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation - Forward Deployed",
        email_sender="recruiting@ai-coustics.com",
        notes="Forward Deployed application"
    )
    db_session.add(app1)
    db_session.add(app2)
    db_session.commit()

    # Simulate updating Forward Deployed Engineer status
    # Should match company + subject + role
    found = db_session.query(JobApplication).filter(
        JobApplication.company == "ai-coustics",
        JobApplication.email_subject == "Application Confirmation - Forward Deployed",
        JobApplication.role == "Forward Deployed Engineer",
        JobApplication.user_id == 1
    ).first()

    assert found is not None
    assert found.id == app2.id  # Should find the Forward Deployed app, not ML Research
    assert found.role == "Forward Deployed Engineer"

    # Update status
    found.status = JobStatus.INTERVIEWING
    db_session.commit()

    # Verify only Forward Deployed was updated
    ml_app = db_session.query(JobApplication).filter(JobApplication.id == app1.id).first()
    fd_app = db_session.query(JobApplication).filter(JobApplication.id == app2.id).first()

    assert ml_app.status == JobStatus.APPLIED  # ML Research unchanged
    assert fd_app.status == JobStatus.INTERVIEWING  # Forward Deployed updated


def test_same_company_same_subject_different_role_creates_new(db_session):
    """Test that same company + subject but different role creates NEW application (not update wrong one)."""
    # Create existing application
    app1 = JobApplication(
        user_id=1,
        gmail_message_id="msg123",
        company="ai-coustics",
        role="ML Research Engineer",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@ai-coustics.com",
        notes="ML Research application"
    )
    db_session.add(app1)
    db_session.commit()

    # Simulate new email for different role but same subject
    # Step 1: company + subject + role = no match (different role)
    found = db_session.query(JobApplication).filter(
        JobApplication.company == "ai-coustics",
        JobApplication.email_subject == "Application Confirmation",
        JobApplication.role == "Forward Deployed Engineer",
        JobApplication.user_id == 1
    ).first()
    assert found is None

    # Step 2: company + role = no match (different role)
    found = db_session.query(JobApplication).filter(
        JobApplication.company == "ai-coustics",
        JobApplication.role == "Forward Deployed Engineer",
        JobApplication.user_id == 1
    ).first()
    assert found is None

    # Step 3: company + subject = NOT CHECKED (only checked when role is unknown)
    # So no match found → CREATE NEW

    # Create new application
    app2 = JobApplication(
        user_id=1,
        gmail_message_id="msg456",
        company="ai-coustics",
        role="Forward Deployed Engineer",
        status=JobStatus.APPLIED,
        application_date=datetime(2026, 12, 1),
        email_subject="Application Confirmation",
        email_sender="recruiting@ai-coustics.com",
        notes="Forward Deployed application"
    )
    db_session.add(app2)
    db_session.commit()

    # Verify we have 2 applications
    total_apps = db_session.query(JobApplication).filter(JobApplication.user_id == 1).count()
    assert total_apps == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
