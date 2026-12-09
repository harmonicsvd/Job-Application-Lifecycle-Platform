import { useEffect } from 'react';

function ReauthorizePage() {
  useEffect(() => {
    // Automatically redirect to re-authorization endpoint
    const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
    window.location.href = `${API_BASE_URL}/api/auth/google/reauthorize`;
  }, []);

  return (
    <div className="min-h-screen bg-[#F5F5F0] flex items-center justify-center">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#226B54] mx-auto mb-4"></div>
        <p className="text-[#17231F]">Re-authorizing Gmail access...</p>
        <p className="text-sm text-[#5A6B64] mt-2">Please approve the consent screen to continue</p>
      </div>
    </div>
  );
}

export default ReauthorizePage;
