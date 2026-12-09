from app.database import SessionLocal
from app.models import GmailToken
from app.utils.encryption import encrypt_gmail_token

def migrate():
    db = SessionLocal()
    try:
        tokens = db.query(GmailToken).all()
        for token in tokens:
            if token.access_token and not token.encrypted_access_token:
                token.encrypted_access_token = encrypt_gmail_token(token.access_token)
            if token.refresh_token and not token.encrypted_refresh_token:
                token.encrypted_refresh_token = encrypt_gmail_token(token.refresh_token)
        db.commit()
        print(f"Migrated {len(tokens)} tokens")
    finally:
        db.close()

if __name__ == "__main__":
    migrate()