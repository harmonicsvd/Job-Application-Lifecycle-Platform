from app.services.gmail_service import GmailService
from app.services.groq_service import GroqAIService
from app.schemas_ai import EmailAnalysisResult
from app.models import ProcessedEmail
from typing import List, Dict
from sqlalchemy.orm import Session

class EmailProcessor:
    """Service to fetch emails and analyze them with LLM"""
    
    def __init__(self, user_id: int = None, db: Session = None):
        self.user_id = user_id
        self.db = db
        self.gmail_service = GmailService(user_id=user_id, db=db)
        self.ai_service = GroqAIService(user_id=user_id)  # Pass user_id to use their API key
    
    async def fetch_and_analyze_emails(self, days_back: int = 7, max_results: int = 50, batch_size: int = 5) -> List[Dict]:
        """
        Fetch emails from Gmail and analyze them with LLM in batches

        Args:
            days_back: Number of days to look back
            max_results: Maximum number of emails to fetch
            batch_size: Number of emails to analyze per API call

        Returns:
            List of dictionaries with email data + LLM analysis
        """
        print(f"[Processor] Starting fetch and analyze with batch_size={batch_size}...")

        # Fetch emails
        emails = self.gmail_service.get_recent_emails(days_back=days_back, max_results=max_results)
        print(f"[Processor] Got {len(emails)} emails from Gmail")

        # Prepare emails for batch analysis
        email_data = [
            {
                'subject': email['subject'],
                'sender': email['sender'],
                'body': email['body'],
                'date': email['date']
            }
            for email in emails
        ]

        # Analyze in batches
        print(f"[Processor] Analyzing {len(email_data)} emails in batches of {batch_size}...")
        analyses = self.ai_service.analyze_emails_batch(email_data, batch_size)

        # Combine results
        analyzed_emails = []
        for email, analysis in zip(emails, analyses):
            analyzed_emails.append({
                'email': email,
                'analysis': analysis
            })

            print(f"[Processor] Email {email['subject'][:50]}... - Job related: {analysis.is_job_related}, Type: {analysis.email_type}")

        print(f"[Processor] Analyzed {len(analyzed_emails)} emails total")
        return analyzed_emails
        
    async def get_job_applications_only(self, days_back: int = 7, max_results: int = 50, batch_size: int = 5, progress_callback=None, processed_message_ids: set = None) -> tuple[List[Dict], bool, bool]:
        """
        Fetch and analyze emails in streaming batches, return only job-related ones

        Returns:
            Tuple of (list of job application emails with LLM analysis, quota_hit_flag, gmail_fetch_failed)
        """
        analyzed_emails, quota_hit, fetch_failed = await self.fetch_and_analyze_emails_streaming(days_back, max_results, batch_size, progress_callback=progress_callback, processed_message_ids=processed_message_ids)

        # Filter for job-related only
        job_emails = [
            item for item in analyzed_emails
            if item['analysis'] and item['analysis'].is_job_related
        ]

        return job_emails, quota_hit, fetch_failed

    async def fetch_and_analyze_emails_streaming(self, days_back: int = 7, max_results: int = 50, groq_batch_size: int = 3, gmail_batch_size: int = 30, progress_callback=None, processed_message_ids: set = None) -> tuple[List[Dict], bool]:
        """
        Fetch and analyze emails in streaming batches to avoid rate limits
        Processes Gmail batches immediately with Groq instead of waiting for all emails

        Args:
            days_back: Number of days to look back
            max_results: Maximum number of emails to fetch
            groq_batch_size: Number of emails per Groq API call
            gmail_batch_size: Number of emails per Gmail batch

        Returns:
            Tuple of (list of dictionaries with email data + LLM analysis, quota_hit_flag, gmail_fetch_failed)
        """
        print(f"[Processor] Starting streaming fetch-and-analyze...")
        print(f"[Processor] Gmail batch size: {gmail_batch_size}, Groq batch size: {groq_batch_size}")

        analyzed_emails = []
        seen_companies = set()  # Track companies seen in this sync session
        quota_hit = False

        try:
            # Process Gmail batches as they arrive
            for gmail_batch in self.gmail_service.get_recent_emails_streaming(days_back, max_results, gmail_batch_size, skip_ids=processed_message_ids):
                # Skip already-processed emails before spending Groq tokens on them
                if processed_message_ids:
                    new_emails = [e for e in gmail_batch if e.get('id') not in processed_message_ids]
                    skipped = len(gmail_batch) - len(new_emails)
                    if skipped:
                        print(f"[Processor] Skipping {skipped} already-processed emails before Groq analysis")
                    gmail_batch = new_emails

                if not gmail_batch:
                    continue

                print(f"[Processor] Processing Gmail batch of {len(gmail_batch)} emails")

                # Prepare emails for Groq analysis
                email_data = [
                    {
                        'subject': email['subject'],
                        'sender': email['sender'],
                        'body': email['body'],
                        'date': email['date']
                    }
                    for email in gmail_batch
                ]

                # Analyze this batch with Groq
                print(f"[Processor] Analyzing {len(email_data)} emails with Groq...")
                base_done = len(analyzed_emails)

                def _groq_progress(local_done: int, _total: int, message: str):
                    if progress_callback:
                        progress_callback(min(base_done + local_done, max_results), max_results, message)

                analyses = self.ai_service.analyze_emails_batch(
                    email_data, groq_batch_size, seen_companies,
                    progress_callback=_groq_progress if progress_callback else None
                )

                # Combine results (zip handles partial results when quota ran out)
                for email, analysis in zip(gmail_batch, analyses):
                    analyzed_emails.append({
                        'email': email,
                        'analysis': analysis
                    })

                    if analysis.is_job_related:
                        print(f"[Processor] ✓ {email['subject'][:40]}... - {analysis.email_type} - {analysis.company_name}")
                        # Track companies seen
                        if analysis.company_name:
                            seen_companies.add(analysis.company_name)
                    elif "error" in str(analysis.reasoning).lower():
                        print(f"[Processor] ✗ {email['subject'][:40]}... - ERROR: {analysis.reasoning[:50]}")

                # Record message IDs for emails that need no further work
                # (non-job-related, successfully analyzed) so future syncs skip
                # them before spending Groq tokens.
                # Job-related emails are NOT recorded here - they are marked as
                # processed by process_analysis_for_application only after the
                # save loop has actually handled them. If the sync dies between
                # analysis and save, they get retried next run instead of being
                # lost. Failed analyses are never recorded, so they retry too.
                # Done before the quota check so partially-analyzed batches count too.
                _ERROR_PREFIXES = ("Batch analysis error", "Request too large")
                batch_items = analyzed_emails[base_done:]
                batch_message_ids = [
                    item['email'].get('id')
                    for item in batch_items
                    if item['email'].get('id')
                    and not item['analysis'].is_job_related
                    and not (item['analysis'].reasoning or "").startswith(_ERROR_PREFIXES)
                ]
                self._record_processed_emails(batch_message_ids)

                # If Groq quota was exhausted mid-batch, keep partial results and stop fetching
                if getattr(self.ai_service, 'quota_hit', False):
                    quota_hit = True
                    print(f"[Processor] Quota exhausted, keeping {len(analyzed_emails)} partial results")
                    break

            print(f"[Processor] Streaming complete: Analyzed {len(analyzed_emails)} emails total")
        except Exception as e:
            # If quota error occurs, return partial results instead of failing completely
            error_str = str(e)
            if "Rate limit reached" in error_str or "Quota exceeded" in error_str:
                print(f"[Processor] Quota error during streaming, returning {len(analyzed_emails)} partial results")
                quota_hit = True
            else:
                print(f"[Processor] Error during streaming: {e}")
                raise

        fetch_failed = getattr(self.gmail_service, 'stream_failed', False)
        return analyzed_emails, quota_hit, fetch_failed

    def _record_processed_emails(self, message_ids: List[str]):
        """Persist analyzed Gmail message IDs so they are skipped on future syncs."""
        if not self.db or not self.user_id or not message_ids:
            return
        try:
            existing = {
                row.gmail_message_id for row in
                self.db.query(ProcessedEmail.gmail_message_id)
                .filter(ProcessedEmail.user_id == self.user_id)
                .filter(ProcessedEmail.gmail_message_id.in_(message_ids))
                .all()
            }
            new_rows = [
                ProcessedEmail(user_id=self.user_id, gmail_message_id=mid)
                for mid in message_ids if mid not in existing
            ]
            if new_rows:
                self.db.add_all(new_rows)
                self.db.commit()
                print(f"[Processor] Recorded {len(new_rows)} processed email IDs")
        except Exception as e:
            self.db.rollback()
            print(f"[Processor] Failed to record processed emails: {e}")