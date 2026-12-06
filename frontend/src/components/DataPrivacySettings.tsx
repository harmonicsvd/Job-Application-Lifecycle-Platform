function DataPrivacySettings() {
  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-text mb-1">API Keys</h3>
        <p className="text-sm text-text-light">
          Your Groq API key is encrypted before storage and never exposed in logs or responses.
        </p>
      </div>

      <div>
        <h3 className="text-lg font-semibold text-text mb-1">Data Isolation</h3>
        <p className="text-sm text-text-light">
          Each user's data is completely isolated and accessible only to them.
        </p>
      </div>

      <div>
        <h3 className="text-lg font-semibold text-text mb-1">Gmail Access</h3>
        <p className="text-sm text-text-light">
          We use Google OAuth with read-only access to fetch your emails. We never send or modify your emails.
        </p>
      </div>
    </div>
  );
}

export default DataPrivacySettings;
