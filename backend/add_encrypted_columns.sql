-- Add encrypted columns to gmail_tokens table
ALTER TABLE gmail_tokens ADD COLUMN IF NOT EXISTS encrypted_access_token TEXT;
ALTER TABLE gmail_tokens ADD COLUMN IF NOT EXISTS encrypted_refresh_token TEXT;
