import os
import base64
import httplib2
from email.mime.text import MIMEText
from googleapiclient.discovery import build
from google_auth_httplib2 import AuthorizedHttp
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from dotenv import load_dotenv
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time
from sqlalchemy.orm import Session
from app.models import GmailToken
from app.utils.encryption import encrypt_gmail_token, decrypt_gmail_token
from app.utils.text import html_to_text

# Load .env
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(backend_dir, '.env'))

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

class GmailService:
    """Service for interacting with Gmail API"""
    
    def __init__(self, user_id: int = None, db: Session = None):
        self.user_id = user_id
        self.db = db
        self.creds = self._get_credentials()
        self.stream_failed = False  # Set True when streaming aborts early due to fetch errors
        if self.creds:
            self.service = self._build_service()

    def _build_service(self):
        """Build Gmail service with an explicit HTTP timeout so requests
        fail fast instead of hanging on stale connections."""
        # build() rejects credentials+http together, so wrap creds in
        # AuthorizedHttp ourselves with an explicit timeout
        http = AuthorizedHttp(self.creds, http=httplib2.Http(timeout=30))
        return build('gmail', 'v1', http=http)
    
    def _get_credentials(self):
        """Get valid credentials from database for the user"""
        if not self.user_id or not self.db:
            raise Exception("User ID and database session required")
        
        # Get token from database
        gmail_token = self.db.query(GmailToken).filter(
            GmailToken.user_id == self.user_id
        ).first()
        
        if not gmail_token:
            raise Exception("No Gmail token found for user")
        
        from google.oauth2.credentials import Credentials
        # Decrypt tokens before using
        access_token = decrypt_gmail_token(gmail_token.encrypted_access_token) if gmail_token.encrypted_access_token else gmail_token.access_token
        refresh_token = decrypt_gmail_token(gmail_token.encrypted_refresh_token) if gmail_token.encrypted_refresh_token else gmail_token.refresh_token
        
        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri=gmail_token.token_uri,
            client_id=gmail_token.client_id,
            client_secret=gmail_token.client_secret,
            scopes=gmail_token.scopes.split(',')
        )
        
        # Refresh if expired
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            # Update in database
            gmail_token.encrypted_access_token = encrypt_gmail_token(creds.token)
            gmail_token.expires_at = creds.expiry
            self.db.commit()
        
        return creds
    
    def get_recent_emails(self, days_back: int = 7, max_results: int = 50,  db: Session = None) -> List[Dict]:
        """
        Fetch recent emails from Gmail with batched fetching to avoid quota limits
        
        Args:
            days_back: How many days back to fetch emails
            max_results: Maximum number of emails to fetch
        
        Returns:
            List of email dictionaries with id, subject, sender, body, date
        """
        if db:
            self.db = db
        # Calculate date filter
        date_filter = (datetime.now() - timedelta(days=days_back)).strftime('%Y/%m/%d')
        
        # Search query
        query = f'after:{date_filter} category:primary'

        print(f"[Gmail] Fetching emails with query: {query}, max_results: {max_results}")
        
        # Batch configuration
        batch_size = 30  # Safe batch size for Gmail quota
        cooldown_seconds = 60  # 1 minute cooldown between batches
        
        emails = []
        page_token = None
        total_fetched = 0
        batch_number = 0
        
        try:
            while total_fetched < max_results:
                batch_number += 1
                # Calculate how many to fetch in this batch
                remaining = max_results - total_fetched
                current_batch_size = min(batch_size, remaining)
                
                print(f"[Gmail] Batch {batch_number}: Fetching {current_batch_size} emails (total: {total_fetched}/{max_results})")
                
                # Fetch message IDs for this batch
                results = self.service.users().messages().list(
                    userId='me',
                    q=query,
                    maxResults=current_batch_size,
                    pageToken=page_token
                ).execute()
                
                messages = results.get('messages', [])
                if not messages:
                    print(f"[Gmail] No more messages found")
                    break
                
                print(f"[Gmail] Batch {batch_number}: Found {len(messages)} message IDs")
                
                # Fetch email details for this batch
                for msg in messages:
                    email_data = self._get_email_details(msg['id'])
                    if email_data:
                        emails.append(email_data)
                        total_fetched += 1
                    # Small delay between individual email fetches
                    time.sleep(0.1)
                
                print(f"[Gmail] Batch {batch_number}: Fetched {len(emails)} emails total")
                
                # Check if we need to fetch more
                if total_fetched >= max_results:
                    break
                
                # Get next page token for pagination
                page_token = results.get('nextPageToken')
                if not page_token:
                    print(f"[Gmail] No more pages available")
                    break
                
                # Cooldown before next batch to respect Gmail quota
                print(f"[Gmail] Waiting {cooldown_seconds} seconds for Gmail quota cooldown...")
                time.sleep(cooldown_seconds)
                    
            print(f"[Gmail] Successfully fetched {len(emails)} full emails")
            return emails
            
        except Exception as e:
            print(f"Error fetching emails: {e}")
            return emails  # Return whatever we've fetched so far
    
    def _get_email_details(self, message_id: str) -> Optional[Dict]:
        """Get full email details including body.

        Retries with a 60s wait on Gmail quota (403 rateLimitExceeded) errors
        since the per-user-per-minute quota resets each minute.
        """
        for attempt in range(3):
            try:
                message = self.service.users().messages().get(
                    userId='me',
                    id=message_id,
                    format='full'
                ).execute()
                break
            except Exception as e:
                is_quota = 'Quota exceeded' in str(e) or 'rateLimitExceeded' in str(e)
                if is_quota and attempt < 2:
                    print(f"[Gmail] Quota hit fetching {message_id}, waiting 60s (attempt {attempt + 1}/3)")
                    time.sleep(60)
                    continue
                print(f"Error getting email details: {e}")
                return None

        # Extract headers
        headers = {}
        for header in message['payload']['headers']:
            headers[header['name'].lower()] = header['value']

        # Extract body and strip HTML markup so downstream consumers
        # (Groq prompt) get real text within their char budget instead of
        # <style>/table junk.
        body = html_to_text(self._extract_body(message['payload']))

        return {
            'id': message_id,
            'subject': headers.get('subject', ''),
            'sender': headers.get('from', ''),
            'date': headers.get('date', ''),
            'body': body,
            'snippet': message.get('snippet', '')
        }
    
    def find_messages_by_subject(self, days_back: int, subject_contains: str, sender_contains: str = "") -> List[Dict]:
        """Find Gmail messages whose subject contains a substring.

        Uses metadata-only fetches (no body download) so it's cheap.
        Returns list of {'id', 'subject', 'sender'} dicts.
        """
        date_filter = (datetime.now() - timedelta(days=days_back)).strftime('%Y/%m/%d')
        query = f'after:{date_filter} category:primary'
        needle = subject_contains.lower()
        sender_needle = sender_contains.lower()
        matches = []
        page_token = None

        while True:
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=500,
                pageToken=page_token
            ).execute()

            for msg in results.get('messages', []):
                meta = self._get_email_metadata(msg['id'])
                if not meta:
                    continue
                if needle in meta['subject'].lower() and (
                    not sender_needle or sender_needle in meta['sender'].lower()
                ):
                    matches.append({'id': msg['id'], **meta})
                time.sleep(0.05)

            page_token = results.get('nextPageToken')
            if not page_token:
                break

        return matches

    def _get_email_metadata(self, message_id: str) -> Optional[Dict]:
        """Fetch only subject/sender headers - much cheaper than format='full'."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='metadata',
                metadataHeaders=['Subject', 'From']
            ).execute()
            headers = {
                h['name'].lower(): h['value']
                for h in message['payload'].get('headers', [])
            }
            return {
                'subject': headers.get('subject', ''),
                'sender': headers.get('from', '')
            }
        except Exception as e:
            print(f"Error getting email metadata: {e}")
            return None

    def _extract_body(self, payload: Dict) -> str:
        """Extract email body from payload"""
        body = ""
        
        if 'body' in payload:
            if 'data' in payload['body']:
                body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
        
        if 'parts' in payload:
            for part in payload['parts']:
                part_body = self._extract_body(part)
                if part_body:
                    body += part_body
        
        return body
    

    def get_recent_emails_streaming(self, days_back: int = 7, max_results: int = 50, batch_size: int = 30, skip_ids: set = None) -> List[Dict]:
        """
        Fetch emails in streaming batches - yields batches as they arrive
        This allows immediate Groq analysis to avoid rate limits

        Args:
            days_back: How many days back to fetch emails
            max_results: Maximum number of message IDs to scan
            batch_size: Number of emails per Gmail batch
            skip_ids: Message IDs to skip BEFORE fetching full bodies
                      (e.g. already-processed emails) - avoids burning
                      Gmail quota on emails we won't analyze anyway

        Yields:
            List of email dictionaries for each batch
        """
        skip_ids = skip_ids or set()
        # Calculate date filter
        date_filter = (datetime.now() - timedelta(days=days_back)).strftime('%Y/%m/%d')

        # Search query
        query = f'after:{date_filter} category:primary'

        print(f"[Gmail] Streaming fetch with query: {query}, max_results: {max_results}, batch_size: {batch_size}")

        page_token = None
        ids_examined = 0
        total_fetched = 0
        batch_number = 0
        skipped_count = 0

        retries = 0
        self.stream_failed = False
        try:
            while ids_examined < max_results:
                batch_number += 1
                # Calculate how many IDs to scan in this batch
                remaining = max_results - ids_examined
                current_batch_size = min(batch_size, remaining)

                print(f"[Gmail] Streaming Batch {batch_number}: Fetching {current_batch_size} emails (total: {ids_examined}/{max_results})")

                try:
                    # Fetch message IDs for this batch
                    results = self.service.users().messages().list(
                        userId='me',
                        q=query,
                        maxResults=current_batch_size,
                        pageToken=page_token
                    ).execute()

                    messages = results.get('messages', [])
                    if not messages:
                        print(f"[Gmail] No more messages found")
                        break

                    print(f"[Gmail] Streaming Batch {batch_number}: Found {len(messages)} message IDs")
                    ids_examined += len(messages)

                    # Fetch email details only for IDs we haven't seen before
                    batch_emails = []
                    for msg in messages:
                        if msg['id'] in skip_ids:
                            skipped_count += 1
                            continue
                        email_data = self._get_email_details(msg['id'])
                        if email_data:
                            batch_emails.append(email_data)
                            total_fetched += 1
                        # Small delay between individual email fetches
                        time.sleep(0.1)
                    if skipped_count:
                        print(f"[Gmail] Skipped {skipped_count} already-processed IDs without fetching bodies")
                except Exception as e:
                    # Transient failures (e.g. broken pipe on a stale keep-alive
                    # connection during long Groq waits) - retry the batch
                    retries += 1
                    is_quota = 'Quota exceeded' in str(e) or 'rateLimitExceeded' in str(e)
                    wait = 60 if is_quota else 2
                    print(f"[Gmail] Batch {batch_number} fetch failed: {e} (retry {retries}/2, waiting {wait}s{' - quota' if is_quota else ''})")
                    if retries >= 2:
                        print("[Gmail] Too many failures, stopping stream early")
                        self.stream_failed = True
                        break
                    try:
                        self.service = self._build_service()
                    except Exception:
                        pass
                    time.sleep(wait)
                    continue
                retries = 0

                print(f"[Gmail] Streaming Batch {batch_number}: Yielding {len(batch_emails)} emails")
                yield batch_emails

                if ids_examined >= max_results:
                    break

                # Get next page token for pagination
                page_token = results.get('nextPageToken')
                if not page_token:
                    print(f"[Gmail] No more pages available")
                    break

            print(f"[Gmail] Streaming complete: Scanned {ids_examined} IDs, fetched {total_fetched} new emails ({skipped_count} already-processed skipped)")

        except Exception as e:
            print(f"Error in streaming fetch: {e}")
            self.stream_failed = True