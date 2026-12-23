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
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .logo {{ text-align: center; margin-bottom: 30px; }}
                .logo-text {{ font-size: 32px; font-weight: bold; color: #226B54; }}
                .logo-dot {{ color: #A8C7A7; }}
                h2 {{ color: #17231F; }}
                .content {{ background: #f9f9f9; padding: 20px; border-radius: 8px; }}
                .footer {{ text-align: center; margin-top: 30px; color: #666; font-size: 14px; }}
                .footer a {{ color: #226B54; text-decoration: none; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="logo">
                    <span class="logo-text">sniff<span class="logo-dot">.</span></span>
                </div>
                <h2>Welcome, {name}!</h2>
                <div class="content">
                    <p>Your access request for sniff. has been approved.</p>
                    <p><strong>Next steps:</strong></p>
                    <ol>
                        <li>Go to sniff. and log in with your Google account</li>
                        <li>You may see a Google warning that the app is unverified. This is normal for apps in testing mode. Click <strong>"Advanced"</strong> then <strong>"Go to sniff. (unsafe)"</strong> to continue</li>
                        <li>Start tracking your job applications!</li>
                    </ol>
                </div>
                <div class="footer">
                    <p>This is an automated email about your sniff. account.</p>
                    <p>Questions? Contact us at <a href="mailto:sniffyourjob@gmail.com">sniffyourjob@gmail.com</a></p>
                    <p>You received this email because you requested access to sniff.</p>
                </div>
            </div>
        </body>
        </html>
    """
    
    message = Mail(
        from_email=FROM_EMAIL,
        to_emails=to_email,
        subject="Your sniff. Access Request Has Been Approved!",
        html_content=html_content
    )
    
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        print(f"Email sent to {to_email}: {response.status_code}")
    except Exception as e:
        print(f"Failed to send email: {e}")