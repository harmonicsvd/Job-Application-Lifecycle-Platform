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
            <p>With your explicit authorization, SNIFF accesses your Gmail inbox to identify job application lifecycle emails. We use the Gmail API with <code>gmail.readonly</code> scope, which allows us to read but not send or delete emails. We only access emails from your Primary inbox that match job application patterns (confirmations, interview invitations, rejections, offers, follow-ups). We do not access your spam, trash, or other labeled folders unless you specifically select them.</p>
            <p>We collect the following Gmail data: message ID, subject line, sender information, email date, and the first 1000 characters of the email body. This limited data is sufficient for AI-powered classification while minimizing data exposure.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">AI Processing with Groq</h2>
            <p>SNIFF uses Groq's AI service to analyze emails and extract structured information (company name, job title, application date, interview date, status). We send the email subject, sender, date, and the first 1000 characters of the email body to Groq for analysis. We do not send complete email bodies to Groq.</p>
            <p>The extracted information is stored in our database. Groq may retain API requests according to their data retention policy. You should review Groq's privacy policy to understand their data handling practices. SNIFF does not use Gmail data to train AI models or improve Groq's services.</p>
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
            <p>Your data is retained for as long as your account remains active. You can delete your account at any time, which will permanently remove all your data from our database. When you delete your account, we also delete your Gmail OAuth tokens, revoking our access to your Gmail.</p>
            <p>You can also delete individual job applications from your dashboard. Deleting an application removes it from our database but does not affect the original email in your Gmail account.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Revoking Gmail Access</h2>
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
              <li><strong>Environment variables:</strong> Sensitive configuration is stored in environment variables, not in code</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Google API Limited Use</h2>
            <p>SNIFF complies with Google's API Limited Use requirements. We only use Gmail data to provide the job application tracking service to you. We do not use Gmail data for advertising, marketing, or any purpose other than the intended functionality of the application. We do not use Gmail data to train AI models or improve our services.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Your Rights</h2>
            <p>Under the GDPR and other privacy regulations, you have the following rights:</p>
            <ul className="list-disc pl-6">
              <li><strong>Right to access:</strong> You can request a copy of all personal data we hold about you</li>
              <li><strong>Right to rectification:</strong> You can request correction of inaccurate data</li>
              <li><strong>Right to erasure:</strong> You can request deletion of your personal data</li>
              <li><strong>Right to data portability:</strong> You can export your data in a structured format</li>
              <li><strong>Right to withdraw consent:</strong> You can revoke our access to your Gmail at any time</li>
              <li><strong>Right to object:</strong> You can object to our processing of your data</li>
            </ul>
            <p>To exercise these rights, please contact us through the contact information provided on our website.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">User Responsibilities</h2>
            <p><strong>Important:</strong> SNIFF is designed to track job application emails. You should only authorize Gmail access for job-related emails. If you choose to include personal or private emails in the synchronization process:</p>
            <ul className="list-disc pl-6">
              <li>SNIFF will analyze these emails using AI to extract job application information</li>
              <li>The email content (subject, sender, first 1000 characters of body) will be sent to Groq for processing</li>
              <li>If any data leakage occurs on Groq's side due to their data handling practices, SNIFF is not responsible</li>
              <li>You should review Groq's privacy policy and terms of service before using SNIFF</li>
            </ul>
            <p>We strongly recommend that you only synchronize job-related emails and avoid including personal, financial, or confidential information in the sync process.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Sharing</h2>
            <p>We do not sell or share your personal data with third parties for marketing purposes. We only share data with the service providers listed above (Google, Groq, Supabase, Railway) as necessary to operate the application. These providers are bound by their own privacy policies and data protection obligations.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Changes to This Policy</h2>
            <p>We may update this privacy policy from time to time. We will notify you of any material changes by posting the new policy on this page and updating the "Last updated" date. We encourage you to review this policy periodically.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Children's Privacy</h2>
            <p>SNIFF is not intended for users under the age of 13. We do not knowingly collect personal information from children under 13. If you are a parent or guardian and believe your child has provided us with personal information, please contact us, and we will delete such information.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Contact Information</h2>
            <p>If you have questions about this privacy policy or our data practices, please contact us through the contact information provided on our website.</p>
          </section>

        </div>
      </div>
    </div>
  );
}

export default PrivacyPolicy;
