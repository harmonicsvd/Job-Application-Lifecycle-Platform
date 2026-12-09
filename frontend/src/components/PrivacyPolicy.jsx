function PrivacyPolicy() {
  return (
    <div className="min-h-screen bg-[#F5F5F0] py-12 px-6">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-4xl font-extrabold font-display text-[#17231F] mb-8 tracking-tight">
          Privacy Policy
        </h1>

        <div className="prose prose-lg text-[#17231F] space-y-6">
          <p className="text-sm text-[#5A6B64]">
            Last updated: {new Date().toLocaleDateString()}
          </p>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">What is SNIFF</h2>
            <p>SNIFF is a job application lifecycle platform that automatically reads your Gmail, identifies genuine job application lifecycle emails (such as application confirmations, interview invitations, rejections, offers, and follow-ups), extracts company name, job title, application date, interview date, and status, and organizes them in a dashboard. SNIFF helps you track the entire lifecycle of your job applications—from the moment you apply through interviews, offers, rejections, and follow-ups—without manual data entry.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Who Operates SNIFF</h2>
            <p>SNIFF is a job application tracking platform developed and operated by an individual developer based in Germany. For privacy inquiries, please contact us through the contact information provided on our website.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Google Account Information</h2>
            <p>When you sign in with Google, we collect your Google account profile information including your name, email address, and profile picture. This information is used to create your account, authenticate your access, and personalize your experience. We do not collect or store your Google password.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Gmail Access</h2>
            <p>With your authorization, SNIFF accesses your Gmail inbox to analyze emails and extract job application details. We use the Gmail API with read-only access to fetch emails from your Primary inbox. We do not send or delete emails from your Gmail account.</p>
            <p>We extract the following information from emails: message ID, subject line, sender information, email date, and the first 1000 characters of the email body. This limited data is sufficient for classification while minimizing data exposure.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">AI Processing with Groq</h2>
            <p>SNIFF uses Groq's AI service to analyze emails and extract structured information (company name, job title, application date, interview date, status). We send the email subject, sender, date, and the first 1000 characters of the email body to Groq for analysis. We do not send complete email bodies to Groq.</p>
            <p>The extracted information is stored in our database. Groq may retain API requests according to their data retention policy. You should review Groq's privacy policy to understand their data handling practices.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Storage</h2>
            <p>We store the following information in our database:</p>
            <ul className="list-disc pl-6">
              <li>Your account profile (name, email, profile picture)</li>
              <li>Job application records (company, role, status, application date, interview date, email subject, email sender, notes)</li>
              <li>Gmail message IDs to prevent duplicate processing</li>
              <li>Your encrypted Groq API key (if you provide one)</li>
              <li>Authentication tokens for session management</li>
            </ul>
            <p>All user data is isolated by user ID. Each user can only access their own job applications and cannot see other users' data.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Third-Party Service Providers</h2>
            <p>We use the following third-party services to operate SNIFF:</p>
            <ul className="list-disc pl-6">
              <li><strong>Google:</strong> Authentication (OAuth 2.0) and Gmail API access</li>
              <li><strong>Groq:</strong> AI email analysis to extract job application details</li>
              <li><strong>Supabase:</strong> PostgreSQL database hosting for account and application records</li>
              <li><strong>Railway:</strong> Cloud hosting for our frontend and backend services</li>
            </ul>
            <p>We have carefully selected these providers and reviewed their data handling practices. Personal data may be transferred to providers located outside the European Economic Area. We ensure appropriate safeguards are in place to protect your data.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Retention and Deletion</h2>
            <p>Your data is retained for as long as your account remains active. You can delete individual job applications from your dashboard. Deleting an application removes it from our database but does not affect the original email in your Gmail account.</p>
            <p>You can revoke SNIFF's access to your Gmail at any time through your Google Account settings (Security → Third-party apps with account access). After revocation, SNIFF will no longer be able to fetch new emails from your Gmail, but your existing job application records will remain in our database.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Security Measures</h2>
            <p>We implement multiple security measures to protect your data:</p>
            <ul className="list-disc pl-6">
              <li><strong>Encryption in transit:</strong> All data is transmitted over HTTPS/TLS</li>
              <li><strong>Encryption at rest:</strong> Sensitive data (Groq API keys) is encrypted using Fernet encryption</li>
              <li><strong>Authentication:</strong> Google OAuth 2.0 with JWT tokens for secure session management</li>
              <li><strong>User isolation:</strong> All database queries are filtered by user ID to prevent cross-user data access</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">User Responsibilities</h2>
            <p><strong>Important:</strong> SNIFF is designed to track job application emails. We strongly recommend that you use a job-related email account (such as an email address created specifically for job applications) when connecting Gmail. If you choose to include personal or private emails in the synchronization process, the email content (subject, sender, first 1000 characters of body) will be sent to Groq for processing. Any data leakage on Groq's side is governed by Groq's data handling practices and terms of service.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Sharing</h2>
            <p>We do not sell or share your personal data with third parties for marketing purposes. We only share data with the service providers listed above (Google, Groq, Supabase, Railway) as necessary to operate the application.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Changes to This Policy</h2>
            <p>We may update this privacy policy from time to time. We will notify you of any material changes by posting the new policy on this page and updating the "Last updated" date.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Contact Information</h2>
            <p>For privacy inquiries, please contact us through the contact information provided on our website.</p>
          </section>

        </div>
      </div>
    </div>
  );
}

export default PrivacyPolicy;
