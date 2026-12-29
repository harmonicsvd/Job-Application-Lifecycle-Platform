import os
import time
from groq import Groq
from typing import Optional, List, Dict, Set
from app.services.ai_service import AIServiceBase
from app.schemas_ai import EmailAnalysisResult
from dotenv import load_dotenv
from app.utils.encryption import decrypt_key
from app.database import SessionLocal
from app.models import User

# Load .env from the backend directory
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(backend_dir, '.env'))

# Token estimator for pre-flight batch sizing. tiktoken's cl100k_base is a
# close approximation of Groq's BPE tokenizer; falls back to a conservative
# chars/3 heuristic if tiktoken is unavailable.
try:
    import tiktoken
    _tokenizer = tiktoken.get_encoding("cl100k_base")
except Exception:
    _tokenizer = None


def estimate_tokens(text: str) -> int:
    """Estimate how many tokens `text` will consume.

    Uses tiktoken when available; otherwise assumes ~3 chars/token
    (conservative for English prose, code, and non-Latin text)."""
    if not text:
        return 0
    if _tokenizer is not None:
        return len(_tokenizer.encode(text))
    return max(1, len(text) // 3)

class GroqAIService(AIServiceBase):
    """Groq-based AI service implementation"""
    
    def __init__(self, user_id: int = None, model: str = "openai/gpt-oss-120b"):
        self.model = model
        self.user_id = user_id
        self.api_key = self._get_api_key()
        if not self.api_key:
            raise ValueError("No Groq API key configured. Please set up your API key in settings.")
        self.client = Groq(api_key=self.api_key)
        self.quota_hit = False
        self.compact_prompt = False
        # Token usage tracking (reset per analyze_emails_batch call)
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
    
    def _get_api_key(self) -> str:
        """Get API key from user's encrypted key or fallback to env"""
        if self.user_id:
            db = SessionLocal()
            try:
                user = db.query(User).filter(User.id == self.user_id).first()
                if user and user.encrypted_groq_key:
                    key = decrypt_key(user.encrypted_groq_key)
                    print(f"[Groq] Using user's encrypted API key for user_id={self.user_id} (starts with: {key[:10]}...)")
                    return key
                else:
                    print(f"[Groq] No user key found for user_id={self.user_id}, using env fallback")
            finally:
                db.close()

        # Fallback to environment key (if any)
        env_key = os.getenv("GROQ_API_KEY")
        print(f"[Groq] Using environment GROQ_API_KEY (first 10 chars: {env_key[:10] if env_key else 'None'}...)")
        return env_key
    
    def analyze_email(
        self,
        email_subject: str,
        email_sender: str,
        email_body: str,
        email_date: Optional[str] = None
    ) -> EmailAnalysisResult:
        """
        Analyze email using Groq LLM
        """
        # Build the prompt
        prompt = self._build_prompt(email_subject, email_sender, email_body, email_date)
        
        try:
            # Call Groq API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at analyzing job application emails. Extract information accurately and return ONLY valid JSON. Return null for any missing information."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.1  # Low temperature for more deterministic output
            )
            
            # Parse the response
            result_text = response.choices[0].message.content
            import json
            result_dict = json.loads(result_text)
            
            # Validate with Pydantic
            return EmailAnalysisResult(**result_dict)
            
        except Exception as e:
            # Return a safe default on error
            return EmailAnalysisResult(
                is_job_related=False,
                email_type=None,
                company_name=None,
                job_title=None,
                application_date=None,
                interview_date=None,
                application_status=None,
                requires_review=True,
                confidence_score=0.0,
                reasoning=f"Error during analysis: {str(e)}"
            )
    
    def health_check(self) -> bool:
        """Check if Groq API is accessible"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=1
            )
            return True
        except Exception as e:
            print(f"Health check error: {e}")
            return False

    def _build_prompt(
        self,
        subject: str,
        sender: str,
        body: str,
        date: Optional[str] = None
    ) -> str:
        """Build the analysis prompt"""
        prompt = f"""You are analyzing emails from the Primary Gmail inbox to identify job application lifecycle events.

Email Details:
- Subject: {subject}
- From: {sender}
- Date: {date or 'Not specified'}
- Body: {body[:3000]}

TASK: Determine if this email is related to a JOB APPLICATION the user has submitted (not job ads or newsletters).

CLASSIFICATION RULES:
- IS JOB APPLICATION (is_job_related=true): Email is a response TO the user's application or a follow-up about an application they submitted.
  Look for: The company acknowledging receipt, responding to the user's application, inviting to next steps, assessments, or interviews
  Examples: "Thank you for your interest", "Your application will be considered", "We've received your application", "Assessment link", "Interview invitation"
  
- IS NOT JOB APPLICATION (is_job_related=false): Job ads, newsletters, invitations to apply, generic job alerts
  Look for: Invitations to apply (not responses), job postings, hiring announcements, job alerts
  Examples: "Apply now", "We're hiring", "Job opening", "Click to apply", "New job opportunities"

EMAIL_TYPES (only if is_job_related=true):
- application_confirmation: Company acknowledges receiving the application, confirms submission, or says application is under review
  Semantic meaning: "We got your application, we're reviewing it"
  
- interview_invitation: Company invites user to interview, sends assessment/test, or confirms they're moving to next stage
  Semantic meaning: "We want to talk to you further, take a test, or move to next step"
  Includes: Assessment platforms (HackerRank, Codility, CodeSignal), test confirmations, interview scheduling, "recruiter will be in touch"
  
- rejection: Company declines the application or says they're moving forward with other candidates
  Semantic meaning: "We're not moving forward with your application"
  
- offer: Company extends a job offer
  Semantic meaning: "We want to hire you"
  
- follow_up: Company provides status update without changing the stage
  Semantic meaning: "Still reviewing, no decision yet"
  
- other_job_related: Job-related but doesn't fit above categories

Extract the following information and return as JSON:
{{
  "is_job_related": true or false,
  "email_type": "application_confirmation" | "interview_invitation" | "rejection" | "offer" | "follow_up" | "other_job_related" | "not_job_related",
  "company_name": "company name or null",
  "job_title": "job title or null",
  "application_date": "YYYY-MM-DD or null",
  "interview_date": "YYYY-MM-DD or null",
  "application_status": "Applied" | "Interviewing" | "Offer" | "Rejected" | "Withdrawn" or null,
  "requires_review": true or false,
  "confidence_score": 0.0 to 1.0,
  "reasoning": "brief explanation of classification"
}}

IMPORTANT:
- is_job_related=true ONLY if email is a response to a submitted application
- Return null for any missing information - do not force extractions
- Do not guess or hallucinate
- application_status should match the email_type: application_confirmation→Applied, interview_invitation→Interviewing, rejection→Rejected, offer→Offer
- For job_title: Extract from subject line first, then body. If not clearly found, return null (do not use "Unknown")
- For company_name: Extract the actual hiring company, NOT the platform (HackerRank, Codility, etc. are platforms, not companies)
- Look for phrases like "at [Company]" or from the email signature to find the real company
- Test/Assessment emails (HackerRank, Codility, CodeSignal) are interview_invitation type
- "Your application will be taken into consideration" or "Your application is under review" = application_confirmation (NOT interview_invitation)
- Assessment confirmation emails ("We've sent your submission") = interview_invitation
"""
        return prompt

    # Estimated prompt tokens per request. Groq's TPM limit is 8000/min and
    # back-to-back requests share that window, so keep headroom.
    TOKEN_BUDGET = 6500

    def _pack_batches(self, emails: List[Dict[str, str]], batch_size: int) -> List[List[Dict[str, str]]]:
        """Group emails so each request's estimated prompt stays under
        TOKEN_BUDGET, with batch_size as a hard cap on emails per request.
        Self-tunes batch count to content size - big emails get small batches,
        small emails get packed together."""
        instruction_overhead = estimate_tokens(self._build_batch_prompt([], None))
        batches, cur, cur_est = [], [], instruction_overhead
        for email in emails:
            body = (email.get("body") or "")[:3000]
            email_est = (
                estimate_tokens(email.get("subject", ""))
                + estimate_tokens(email.get("sender", ""))
                + estimate_tokens(email.get("date", ""))
                + estimate_tokens(body)
                + 60  # per-email formatting overhead in the prompt template
            )
            if cur and (cur_est + email_est > self.TOKEN_BUDGET or len(cur) >= batch_size):
                batches.append(cur)
                cur, cur_est = [], instruction_overhead
            cur.append(email)
            cur_est += email_est
        if cur:
            batches.append(cur)
        return batches

    def analyze_emails_batch(
        self,
        emails: List[Dict[str, str]],
        batch_size: int = 3,
        seen_companies: Optional[set] = None,
        progress_callback=None
    ) -> List[EmailAnalysisResult]:
        """
        Analyze multiple emails in batches to reduce API calls

        Args:
            emails: List of email dicts with 'subject', 'sender', 'body', 'date'
            batch_size: Number of emails to analyze per API call
            progress_callback: Optional callable(done, total, message) invoked after each sub-batch

        Returns:
            List of EmailAnalysisResult
        """
        results = []
        self.quota_hit = False
        # NOTE: token counters are cumulative per service instance (one sync),
        # not reset here since this method is called once per Gmail batch.

        batches = self._pack_batches(emails, batch_size)

        # Process in batches
        done = 0
        for bi, batch in enumerate(batches):
            print(f"[Groq] Processing batch {bi + 1}/{len(batches)} ({len(batch)} emails)")

            # Retry logic for TPM errors with exponential backoff
            max_retries = 3
            retry_count = 0
            success = False

            while retry_count < max_retries and not success:
                try:
                    # Build batch prompt
                    batch_prompt = self._build_batch_prompt(batch, seen_companies)

                    # Call Groq API
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You are an expert at analyzing job application emails. Extract information accurately and return ONLY valid JSON. Return null for any missing information."
                            },
                            {
                                "role": "user",
                                "content": batch_prompt
                            }
                        ],
                        response_format={"type": "json_object"},
                        temperature=0.1
                    )

                    # Track token usage for cost/quota visibility
                    if getattr(response, 'usage', None):
                        pt = getattr(response.usage, 'prompt_tokens', 0) or 0
                        ct = getattr(response.usage, 'completion_tokens', 0) or 0
                        self.total_prompt_tokens += pt
                        self.total_completion_tokens += ct
                        print(f"[Groq] Batch {bi + 1}: {pt} prompt + {ct} completion tokens")

                    # Parse the response
                    result_text = response.choices[0].message.content
                    import json
                    result_dict = json.loads(result_text)

                    # Validate each result
                    if "results" in result_dict:
                        for item in result_dict["results"]:
                            results.append(EmailAnalysisResult(**item))
                    else:
                        # Fallback: single result
                        results.append(EmailAnalysisResult(**result_dict))

                    success = True

                except Exception as e:
                    print(f"[Groq] Batch analysis error: {e}")
                    error_str = str(e)

                    # Request too large (413) - split the batch in half and
                    # retry recursively so no email is silently skipped. A
                    # single oversized email still falls back to a safe default.
                    if "Request too large" in error_str or "Error code: 413" in error_str:
                        if len(batch) > 1:
                            print(f"[Groq] Request too large ({len(batch)} emails), splitting batch")
                            mid = len(batch) // 2
                            for sub_batch in (batch[:mid], batch[mid:]):
                                sub_results = self.analyze_emails_batch(
                                    sub_batch, batch_size=len(sub_batch),
                                    seen_companies=seen_companies
                                )
                                results.extend(sub_results)
                                if self.quota_hit:
                                    return results
                            success = True
                        else:
                            print(f"[Groq] Single email too large, marking as failed")
                            results.append(EmailAnalysisResult(
                                is_job_related=False,
                                email_type=None,
                                company_name=None,
                                job_title=None,
                                application_date=None,
                                interview_date=None,
                                application_status=None,
                                requires_review=True,
                                confidence_score=0.0,
                                reasoning=f"Request too large for analysis: {str(e)[:100]}"
                            ))
                            success = True
                    # Check if it's a TPM error (tokens per minute)
                    elif "tokens per minute" in error_str or "TPM" in error_str:
                        if retry_count < max_retries - 1:
                            # Exponential backoff: 1s, 2s, 4s
                            wait_time = 2 ** retry_count
                            print(f"[Groq] TPM rate limit hit. Waiting {wait_time}s before retry (attempt {retry_count + 1}/{max_retries})")
                            time.sleep(wait_time)
                            retry_count += 1
                            continue
                        else:
                            # Max retries reached - return partial results instead of losing them
                            print(f"[Groq] Max retries reached for TPM error, returning partial results")
                            self.quota_hit = True
                            return results
                    # TPD or other quota errors - stop and keep partial results
                    elif "tokens per day" in error_str or "TPD" in error_str or "Rate limit reached" in error_str or "429" in error_str:
                        print(f"[Groq] Quota exhausted, returning {len(results)} partial results")
                        self.quota_hit = True
                        return results
                    # Other errors - return safe defaults
                    else:
                        print(f"[Groq] Non-quota error, returning safe defaults")
                        for email in batch:
                            results.append(EmailAnalysisResult(
                                is_job_related=False,
                                email_type=None,
                                company_name=None,
                                job_title=None,
                                application_date=None,
                                interview_date=None,
                                application_status=None,
                                requires_review=True,
                                confidence_score=0.0,
                                reasoning=f"Batch analysis error: {str(e)}"
                            ))
                        success = True

            if progress_callback:
                progress_callback(done + len(batch), len(emails), "Analyzing emails...")
            done += len(batch)

        print(f"[Groq] Token usage so far this sync: {self.total_prompt_tokens} prompt + {self.total_completion_tokens} completion = {self.total_prompt_tokens + self.total_completion_tokens} total")
        return results

    def _build_batch_prompt(self, emails: List[Dict[str, str]], seen_companies: Optional[set] = None) -> str:
        """Build a prompt for analyzing multiple emails at once"""

        if self.compact_prompt:
            return self._build_compact_batch_prompt(emails, seen_companies)

        # Format seen companies context
        companies_context = ""
        if seen_companies:
            companies_context = "\n".join([f"- {company}" for company in seen_companies])

        emails_text = ""
        for idx, email in enumerate(emails, 1):
            emails_text += f"""
    EMAIL {idx}:
    - Subject: {email['subject']}
    - From: {email['sender']}
    - Date: {email.get('date', 'Not specified')}
    - Body: {email['body'][:3000]}

    """

        prompt = f"""You are analyzing emails from the Primary Gmail inbox to identify job application lifecycle events.

Companies already seen in this sync session:
{companies_context if companies_context else "None yet"}

    {emails_text}

    TASK: For EACH email above, determine if it is related to a JOB APPLICATION the user has submitted (not job ads or newsletters).

    CLASSIFICATION RULES:
    - IS JOB APPLICATION (is_job_related=true): Email is a response TO the user's application or a follow-up about an application they submitted.
      Look for: The company acknowledging receipt, responding to the user's application, inviting to next steps, assessments, or interviews
      Examples: "Thank you for your interest", "Your application will be considered", "We've received your application", "Assessment link", "Interview invitation"
      
    - IS NOT JOB APPLICATION (is_job_related=false): Job ads, newsletters, invitations to apply, generic job alerts
      Look for: Invitations to apply (not responses), job postings, hiring announcements, job alerts
      Examples: "Apply now", "We're hiring", "Job opening", "Click to apply", "New job opportunities"

    EMAIL_TYPES (only if is_job_related=true):
    - application_confirmation: Company acknowledges receiving the application, confirms submission, or says application is under review
      Semantic meaning: "We got your application, we're reviewing it"
      
    - interview_invitation: Company invites user to interview, sends assessment/test, or confirms they're moving to next stage
      Semantic meaning: "We want to talk to you further, take a test, or move to next step"
      Includes: Assessment platforms (HackerRank, Codility, CodeSignal), test confirmations, interview scheduling, "recruiter will be in touch"
      
    - rejection: Company declines the application or says they're moving forward with other candidates
      Semantic meaning: "We're not moving forward with your application"
      
    - offer: Company extends a job offer
      Semantic meaning: "We want to hire you"
      
    - follow_up: Company provides status update without changing the stage
      Semantic meaning: "Still reviewing, no decision yet"
      
    - other_job_related: Job-related but doesn't fit above categories

    Return a JSON object with a "results" array containing analysis for each email:
    {{
    "results": [
        {{
        "is_job_related": true or false,
        "email_type": "application_confirmation" | "interview_invitation" | "rejection" | "offer" | "follow_up" | "other_job_related" | "not_job_related",
        "company_name": "company name or null",
        "job_title": "job title or null",
        "application_date": "YYYY-MM-DD or null",
        "interview_date": "YYYY-MM-DD or null",
        "application_status": "Applied" | "Interviewing" | "Offer" | "Rejected" | "Withdrawn" or null,
        "requires_review": true or false,
        "confidence_score": 0.0 to 1.0,
        "reasoning": "brief explanation of classification"
        }},
        // ... more results for each email
    ]
    }}

    IMPORTANT:
    - Return exactly {len(emails)} results in the array
    - is_job_related=true ONLY if email is a response to a submitted application
    - Return null for any missing information - do not force extractions
    - Do not guess or hallucinate
    - application_status should match the email_type: application_confirmation→Applied, interview_invitation→Interviewing, rejection→Rejected, offer→Offer
    - For job_title: Extract from subject line first, then body. If not clearly found, return null (do not use "Unknown")
    - For company_name: Extract the actual hiring company, NOT the platform (HackerRank, Codility, etc. are platforms, not companies)
    - Look for phrases like "at [Company]" or from the email signature to find the real company
    - Test/Assessment emails (HackerRank, Codility, CodeSignal) are interview_invitation type
    - "Your application will be taken into consideration" or "Your application is under review" = application_confirmation (NOT interview_invitation)
    - Assessment confirmation emails ("We've sent your submission") = interview_invitation
    - When extracting company_name, check if it matches any company already seen in this sync session
    - If you see a company that matches a previously seen company, use the same company name to maintain consistency
    """
        return prompt

    def _build_compact_batch_prompt(self, emails: List[Dict[str, str]], seen_companies: Optional[set] = None) -> str:
        """Compressed variant of _build_batch_prompt - same rules, ~50% fewer tokens"""
        companies_context = ""
        if seen_companies:
            companies_context = "\n".join(f"- {c}" for c in seen_companies)

        emails_text = ""
        for idx, email in enumerate(emails, 1):
            emails_text += f"""
EMAIL {idx}:
Subject: {email['subject']}
From: {email['sender']}
Date: {email.get('date', 'Not specified')}
Body: {email['body'][:3000]}
"""

        return f"""Classify each email below for a job application tracker. is_job_related=true ONLY for responses to applications the user submitted (confirmations, updates, interviews, rejections, offers) - NOT job ads, newsletters, or "apply now" invitations.

Companies seen this session:
{companies_context if companies_context else "None"}
{emails_text}
email_type (only if is_job_related=true):
- application_confirmation: acknowledges receipt / under review ("we received your application", "under consideration")
- interview_invitation: interview, assessment/test (HackerRank, Codility, CodeSignal), next stage, "recruiter will be in touch"
- rejection: declined / moving forward with other candidates
- offer: job offer extended
- follow_up: status update, no stage change
- other_job_related: job-related but none of the above

Return JSON only: {{"results": [{{"is_job_related": bool, "email_type": "application_confirmation|interview_invitation|rejection|offer|follow_up|other_job_related|not_job_related", "company_name": str|null, "job_title": str|null, "application_date": "YYYY-MM-DD|null", "interview_date": "YYYY-MM-DD|null", "application_status": "Applied|Interviewing|Offer|Rejected|Withdrawn|null", "requires_review": bool, "confidence_score": 0.0-1.0, "reasoning": str}}]}} - exactly {len(emails)} results, same order as emails.

Rules:
- null for missing fields; never guess or use "Unknown"
- application_status must match email_type: confirmation→Applied, interview_invitation→Interviewing, rejection→Rejected, offer→Offer
- job_title: subject first, then body; null if unclear
- company_name: the hiring company, NOT the platform (HackerRank, Codility etc. are platforms)
- reuse company names from the seen-companies list for consistency
- "application under review / taken into consideration" = application_confirmation, NOT interview_invitation
- assessment submission confirmations = interview_invitation
"""