import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY")
FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "noreply@sniff.app")

def send_approval_email(to_email, name):
    """Send approval email when access request is approved"""
    if not SENDGRID_API_KEY:
        print("Warning: SENDGRID_API_KEY not set, skipping email")
        return
    
    html_content = f"""
        <html>
        <body>
            <h2>Welcome to SNIFF, {name}!</h2>
            <p>Your access request has been approved.</p>
            <p><strong>Next steps:</strong></p>
            <ol>
                <li>Log in to SNIFF with your Google account</li>
                <li>If you don't see the app in Google Console, wait a few minutes for the admin to add you as a test user</li>
                <li>Start tracking your job applications!</li>
            </ol>
            <p>If you have any issues, feel free to reach out.</p>
            <p>— The SNIFF Team</p>
        </body>
        </html>
    """
    
    message = Mail(
        from_email=FROM_EMAIL,
        to_emails=to_email,
        subject="Your SNIFF Access Request Has Been Approved!",
        html_content=html_content
    )
    
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        print(f"Email sent to {to_email}: {response.status_code}")
    except Exception as e:
        print(f"Failed to send email: {e}")