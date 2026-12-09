from cryptography.fernet import Fernet
import os

# Load encryption key for Groq API keys (existing)
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
if not ENCRYPTION_KEY:
    raise ValueError("ENCRYPTION_KEY not set in environment variables")

fernet = Fernet(ENCRYPTION_KEY)

# Load encryption key for Gmail tokens (new)
GMAIL_ENCRYPTION_KEY = os.getenv("GMAIL_TOKEN_ENCRYPTION_KEY")
if not GMAIL_ENCRYPTION_KEY:
    raise ValueError("GMAIL_TOKEN_ENCRYPTION_KEY not set in environment variables")

GMAIL_FERNET = Fernet(GMAIL_ENCRYPTION_KEY)

def encrypt_key(key: str) -> str:
    """Encrypt an API key for storage (Groq keys)"""
    return fernet.encrypt(key.encode()).decode()

def decrypt_key(encrypted_key: str) -> str:
    """Decrypt an API key for use (Groq keys)"""
    return fernet.decrypt(encrypted_key.encode()).decode()

def encrypt_gmail_token(token: str) -> str:
    """Encrypt a Gmail OAuth token for storage"""
    if not GMAIL_FERNET:
        raise ValueError("GMAIL_TOKEN_ENCRYPTION_KEY not configured")
    return GMAIL_FERNET.encrypt(token.encode()).decode()

def decrypt_gmail_token(encrypted_token: str) -> str:
    """Decrypt a Gmail OAuth token for use"""
    if not GMAIL_FERNET:
        raise ValueError("GMAIL_TOKEN_ENCRYPTION_KEY not configured")
    return GMAIL_FERNET.decrypt(encrypted_token.encode()).decode()