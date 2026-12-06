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
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Information We Collect</h2>
            <p>We collect information necessary to provide our job application tracking service, including your email address, job application details (company, role, status, dates), and Gmail data when you authorize us to access your email.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">How We Use Your Information</h2>
            <p>We use your information to authenticate your account, automatically extract job application details from your Gmail, organize your applications in a dashboard, and help you track your job search progress.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Storage and Security</h2>
            <p>Your data is stored securely in our database with industry-standard security measures. We use encryption to protect sensitive information.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Your Rights</h2>
            <p>You have the right to access, delete, or export your data at any time. You can also revoke our access to your Gmail account. Deleting your account will permanently remove all your data.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Data Sharing</h2>
            <p>We do not sell or share your personal data with third parties for marketing purposes. We may share data with service providers necessary to operate our application.</p>
          </section>

          <section>
            <h2 className="text-2xl font-semibold text-[#17231F] mt-8 mb-4">Contact Us</h2>
            <p>
              If you have questions about this privacy policy, please contact us at: <a href="mailto:support@sniffyourjobs.com" className="text-[#226B54] hover:underline">support@sniffyourjobs.com</a>
            </p>
          </section>
        </div>
      </div>
    </div>
  );
}

export default PrivacyPolicy;
