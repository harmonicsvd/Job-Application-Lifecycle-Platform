from cryptography.fernet import Fernet
import os

# Load encryption key from .env
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
if not ENCRYPTION_KEY:
    raise ValueError("ENCRYPTION_KEY not set in environment variables")

fernet = Fernet(ENCRYPTION_KEY)

def encrypt_key(key: str) -> str:
    """Encrypt an API key for storage"""
    return fernet.encrypt(key.encode()).decode()

def decrypt_key(encrypted_key: str) -> str:
    """Decrypt an API key for use"""
    return fernet.decrypt(encrypted_key.encode()).decode()