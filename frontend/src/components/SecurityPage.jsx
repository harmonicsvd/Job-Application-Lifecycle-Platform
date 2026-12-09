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
            <p>SNIFF uses Google OAuth 2.0 for secure authentication. When you sign in, Google provides an access token that we use to authenticate your session. We do not store your Google password. Access tokens are managed as JSON Web Tokens (JWT) and are stored securely in your browser's local storage.</p>
            <p>Each user's job application records are strictly isolated by user ID. Database queries always include a user ID filter, ensuring you can only access your own data. We never expose other users' information to anyone.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Encryption</h2>
            <p>We implement multiple layers of encryption to protect your data:</p>
            <ul className="list-disc pl-6">
              <li><strong>Encryption in transit:</strong> All data transmitted between your browser and our servers is encrypted using HTTPS/TLS (Transport Layer Security)</li>
              <li><strong>Encryption at rest:</strong> Sensitive data such as your Groq API key is encrypted using Fernet symmetric encryption before storage in our database</li>
              <li><strong>Secure secret management:</strong> Encryption keys and other sensitive configuration are stored as environment variables, not in source code</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Gmail Permissions</h2>
            <p>SNIFF requests access to your Gmail with the <code>gmail.readonly</code> scope. This scope allows us to:</p>
            <ul className="list-disc pl-6">
              <li>Read emails from your Gmail inbox</li>
              <li>Access email metadata (subject, sender, date, message ID)</li>
              <li>Access email body content for analysis</li>
            </ul>
            <p>SNIFF does NOT have permission to:</p>
            <ul className="list-disc pl-6">
              <li>Send emails on your behalf</li>
              <li>Delete emails from your Gmail</li>
              <li>Modify emails in your Gmail</li>
              <li>Access your Gmail contacts or other Google services</li>
            </ul>
            <p>We only access emails from your Primary inbox that appear to be job application related. We do not access your spam, trash, or other labeled folders unless you specifically select them.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Gmail Data Processing</h2>
            <p>When we access your Gmail, we extract the following information:</p>
            <ul className="list-disc pl-6">
              <li>Message ID (to prevent duplicate processing)</li>
              <li>Subject line</li>
              <li>Sender information</li>
              <li>Email date</li>
              <li>First 1000 characters of the email body (for AI analysis)</li>
            </ul>
            <p>We do not store complete email bodies in our database. Only the extracted job application information (company, role, status, dates) is stored. The Gmail message ID is stored to prevent processing the same email multiple times.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">AI Processing with Groq</h2>
            <p>SNIFF sends the following data to Groq for AI-powered email analysis:</p>
            <ul className="list-disc pl-6">
              <li>Email subject</li>
              <li>Email sender</li>
              <li>Email date</li>
              <li>First 1000 characters of the email body</li>
            </ul>
            <p>We do not send complete email bodies to Groq. This limited data is sufficient for classification while minimizing data exposure. The extracted information (company name, job title, status, dates) is stored in our database. We do not use Gmail data to train AI models or improve Groq's services.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Deletion and Disconnection</h2>
            <p>You can delete your data and disconnect SNIFF from your Gmail at any time:</p>
            <ul className="list-disc pl-6">
              <li><strong>Delete individual applications:</strong> Use the delete button on your dashboard to remove specific job applications</li>
              <li><strong>Delete your account:</strong> Contact us to request full account deletion, which permanently removes all your data</li>
              <li><strong>Revoke Gmail access:</strong> Go to Google Account settings → Security → Third-party apps with account access → Revoke access to SNIFF</li>
            </ul>
            <p>After revoking Gmail access, SNIFF will no longer be able to fetch new emails from your Gmail, but your existing job application records will remain in our database until you delete them or your account.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">User Data Isolation</h2>
            <p>Each user's data is strictly isolated:</p>
            <ul className="list-disc pl-6">
              <li>All database queries include a user ID filter</li>
              <li>You can only view, edit, or delete your own job applications</li>
              <li>You cannot access other users' data through the application interface</li>
              <li>Gmail OAuth tokens are stored per-user and cannot be used to access other users' Gmail</li>
              <li>Groq API keys are encrypted and stored per-user in the database</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Session Management</h2>
            <p>Authentication tokens (JWT) are stored in your browser's local storage. These tokens are used to authenticate your requests to our backend. Tokens have a limited validity period and must be refreshed periodically. When you log out, the token is removed from your browser.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Infrastructure Security</h2>
            <p>SNIFF is hosted on Railway, a cloud platform that provides:</p>
            <ul className="list-disc pl-6">
              <li>Secure HTTPS connections for all traffic</li>
              <li>Container isolation for frontend and backend services</li>
              <li>Automated security updates for the hosting platform</li>
              <li>Regular backups of database data</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Reporting Security Issues</h2>
            <p>If you discover a security vulnerability in SNIFF, please report it responsibly through the contact information provided on our website. We will investigate and address security issues promptly.</p>
          </section>

        </div>
      </div>
    </div>
  );
}

export default SecurityPage;
