function SecurityPage() {
  return (
    <div className="min-h-screen bg-[#F5F5F0] py-12 px-6">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-4xl font-extrabold font-display text-[#17231F] mb-8 tracking-tight">
          Security
        </h1>

        <div className="prose prose-lg text-[#17231F] space-y-6">
          <p className="text-sm text-[#5A6B64]">
            Last updated: {new Date().toLocaleDateString()}
          </p>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">What is SNIFF</h2>
            <p>SNIFF is a job application lifecycle platform that automatically reads your Gmail, identifies genuine job application lifecycle emails (such as application confirmations, interview invitations, rejections, offers, and follow-ups), extracts company name, job title, application date, interview date, and status, and organizes them in a dashboard. SNIFF helps you track the entire lifecycle of your job applications—from the moment you apply through interviews, offers, rejections, and follow-ups—without manual data entry. SNIFF does not find jobs for you; it only tracks applications you have already submitted.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Authentication and Account Protection</h2>
            <p>SNIFF uses Google OAuth 2.0 for secure authentication. When you sign in, Google provides an access token that we use to authenticate your session. We do not store your Google password. Access tokens are managed as JSON Web Tokens (JWT) and are stored in your browser's local storage.</p>
            <p>Each user's job application records are strictly isolated by user ID. Database queries always include a user ID filter, ensuring you can only access your own data.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Encryption</h2>
            <p>We implement multiple layers of encryption to protect your data:</p>
            <ul className="list-disc pl-6">
              <li><strong>Encryption in transit:</strong> All data is transmitted over HTTPS/TLS</li>
              <li><strong>Encryption at rest:</strong> Sensitive data (Groq API keys) is encrypted using Fernet encryption</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Gmail Permissions</h2>
            <p>SNIFF requests read-only access to Gmail. This scope allows us to read emails from your Gmail inbox and access email metadata and body content for analysis.</p>
            <p>SNIFF does NOT have permission to send or delete emails from your Gmail account.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Gmail Data Processing</h2>
            <p>When we access your Gmail, we extract the following information: message ID, subject line, sender information, email date, and the first 1000 characters of the email body. We do not store complete email bodies in our database.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">AI Processing with Groq</h2>
            <p>SNIFF sends the email subject, sender, date, and the first 1000 characters of the email body to Groq for analysis. We do not send complete email bodies to Groq.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Deletion and Disconnection</h2>
            <p>You can delete individual job applications from your dashboard. You can revoke SNIFF's access to your Gmail at any time through your Google Account settings (Security → Third-party apps with account access).</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">User Data Isolation</h2>
            <p>Each user's data is strictly isolated by user ID. You can only access your own job applications and cannot see other users' data.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Infrastructure Security</h2>
            <p>SNIFF is hosted on Railway, a cloud platform that provides secure HTTPS connections and container isolation for frontend and backend services.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Reporting Security Issues</h2>
            <p>If you discover a security vulnerability in SNIFF, please report it responsibly through the contact information provided on our website.</p>
          </section>

        </div>
      </div>
    </div>
  );
}

export default SecurityPage;
