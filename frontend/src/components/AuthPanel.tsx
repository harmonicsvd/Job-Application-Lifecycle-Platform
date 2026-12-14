import { useState } from "react";
import toast from 'react-hot-toast';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export default function AuthPanel() {
  const [requestName, setRequestName] = useState('');
  const [requestEmail, setRequestEmail] = useState('');

  const handleRequestAccess = async () => {
    if (!requestName || !requestEmail) {
      toast.error('Please fill in your name and email', { duration: Infinity });
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/access/request-access`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: requestName,
          email: requestEmail
        })
      });

      if (response.ok) {
        toast.success('Request submitted! We\'ll review and contact you. Check your spam folder.', { duration: Infinity });
        setRequestName('');
        setRequestEmail('');
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Failed to submit request', { duration: Infinity });
      }
    } catch (error) {
      toast.error('Error submitting request', { duration: Infinity });
    }
  };

  return (
    <div id="auth" className="w-full max-w-[480px] rounded-3xl border border-[#DDE2DA] bg-white p-8 shadow-xl">
      <h2 className="mb-1 text-2xl font-semibold text-[#17231F]">Request access</h2>
      
      <p className="mb-6 text-sm text-[#5A6B64]">
        Please use a job-related Gmail account for connecting to SNIFF.
      </p>
      
      <div className="space-y-3">
        <input
          type="text"
          placeholder="Your name"
          value={requestName}
          onChange={(e) => setRequestName(e.target.value)}
          className="w-full rounded-full border border-[#DDE2DA] px-5 py-3 font-medium text-[#17231F] focus:outline-none focus:border-[#226B54]"
        />
        <input
          type="email"
          placeholder="Your email"
          value={requestEmail}
          onChange={(e) => setRequestEmail(e.target.value)}
          className="w-full rounded-full border border-[#DDE2DA] px-5 py-3 font-medium text-[#17231F] focus:outline-none focus:border-[#226B54]"
        />
        <button
          onClick={handleRequestAccess}
          className="w-full rounded-full bg-[#226B54] px-6 py-3 font-medium text-white transition-colors hover:bg-[#1a5a46]"
        >
          Submit
        </button>
      </div>

      <div className="mt-6 pt-6 border-t border-[#DDE2DA] flex justify-center gap-6 text-xs text-[#5A6B64]">
        <a href="/privacy" className="hover:text-[#17231F] transition-colors">Privacy Policy</a>
        <a href="/security" className="hover:text-[#17231F] transition-colors">Security</a>
        <a href="/terms" className="hover:text-[#17231F] transition-colors">Terms of Service</a>
      </div>
    </div>
  );
}