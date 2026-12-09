function TermsOfService() {
  return (
    <div className="min-h-screen bg-[#F5F5F0] py-12 px-6">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-4xl font-extrabold font-display text-[#17231F] mb-8 tracking-tight">
          Terms of Service
        </h1>

        <div className="prose prose-lg text-[#17231F] space-y-6">
          <p className="text-sm text-[#5A6B64]">
            Last updated: {new Date().toLocaleDateString()}
          </p>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Acceptance of Terms</h2>
            <p>
              By using SNIFF, you agree to these terms of service. If you do not agree to these terms, please do not use our service.
            </p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Description of Service</h2>
            <p>
              SNIFF is a job application lifecycle platform that automatically reads your Gmail, identifies genuine job application lifecycle emails (such as application confirmations, interview invitations, rejections, offers, and follow-ups), extracts company name, job title, application date, interview date, and status, and organizes them in a dashboard. SNIFF helps you track the entire lifecycle of your job applications—from the moment you apply through interviews, offers, rejections, and follow-ups—without manual data entry. SNIFF does not find jobs for you; it only tracks applications you have already submitted.
            </p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">User Responsibilities</h2>
            <p>You are responsible for:</p>
            <ul className="list-disc pl-6 space-y-2">
              <li>Maintaining the security of your account credentials</li>
              <li>Providing accurate information when using our service</li>
              <li>Using our service in compliance with applicable laws</li>
              <li>Authorizing only the permissions you intend to grant to your Gmail account</li>
            </ul>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Account Termination</h2>
            <p>
              We reserve the right to suspend or terminate your account if you violate these terms of service or engage in fraudulent activity.
            </p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Limitation of Liability</h2>
            <p>
              SNIFF is provided "as is" without warranties of any kind. We are not liable for any damages arising from your use of our service.
            </p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Changes to Terms</h2>
            <p>
              We may update these terms of service from time to time. We will notify you of any material changes by posting the new terms on this page.
            </p>
          </section>


        </div>
      </div>
    </div>
  );
}

export default TermsOfService;
