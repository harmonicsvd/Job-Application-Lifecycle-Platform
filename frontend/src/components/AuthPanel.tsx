import { useState } from "react";
import { useAuth } from '../contexts/AuthContext';
import toast from 'react-hot-toast';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

type Tab = "login" | "signup";

export default function AuthPanel() {
  const [tab, setTab] = useState<Tab>("login");
  const { login: _login } = useAuth();
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [requestName, setRequestName] = useState('');
  const [requestEmail, setRequestEmail] = useState('');
  const [requestReason, setRequestReason] = useState('');

  const handleGoogleAuth = () => {
    window.location.href = `${API_BASE_URL}/api/auth/google`;
  };

  const handleRequestAccess = async () => {
    if (!requestName || !requestEmail) {
      toast.error('Please fill in your name and email');
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/access/request-access`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: requestName,
          email: requestEmail,
          reason: requestReason
        })
      });
      
      if (response.ok) {
        toast.success('Request submitted! We\'ll review and contact you.');
        setShowRequestForm(false);
        setRequestName('');
        setRequestEmail('');
        setRequestReason('');
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Failed to submit request');
      }
    } catch (error) {
      toast.error('Error submitting request');
    }
  };

  return (
    <div id="auth" className="w-full rounded-3xl border border-[#DDE2DA] bg-white p-10 shadow-xl">
      <p className="text-base text-[#5A6B64] mb-8 leading-relaxed text-center">
        Let <span className="font-extrabold font-display lowercase tracking-tight text-[#17231F]">sniff<span className="text-[#6B8E7B]">.</span></span> handle the tracking.
      </p>

      <div className="mb-8 grid grid-cols-2 rounded-full bg-[#E8E8E3] p-1.5 text-sm font-medium">
        {(["login", "signup"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-full py-2.5 transition-colors ${
              tab === t
                ? "bg-white text-[#17231F] shadow-sm"
                : "text-[#5A6B64] hover:text-[#17231F]"
            }`}
          >
            {t === "login" ? "Log in" : "Sign up"}
          </button>
        ))}
      </div>

      <button
        onClick={handleGoogleAuth}
        className="mb-6 flex w-full items-center justify-center gap-3 rounded-full border border-[#DDE2DA] bg-white px-6 py-3.5 font-medium text-[#17231F] transition-colors hover:border-[#226B54]"
      >
        <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
          <path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z" />
          <path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z" />
          <path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-7.9l-6.5 5C9.5 39.6 16.2 44 24 44z" />
          <path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-4.2-4.1 5.6l6.2 5.2C36.9 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z" />
        </svg>
        {tab === "login" ? "Continue with Google" : "Sign up with Google"}
      </button>
      <p className="text-center text-xs text-[#5A6B64]">
        Google is the only sign-in method.
      </p>

      {!showRequestForm ? (
        <button
          onClick={() => setShowRequestForm(true)}
          className="mt-4 w-full rounded-full border border-[#DDE2DA] bg-[#F5F5F0] px-6 py-3 text-sm font-medium text-[#17231F] transition-colors hover:border-[#226B54]"
        >
          Request Access
        </button>
      ) : (
        <div className="mt-4 space-y-3">
          <input
            type="text"
            placeholder="Your name"
            value={requestName}
            onChange={(e) => setRequestName(e.target.value)}
            className="w-full rounded-full border border-[#DDE2DA] px-4 py-2 text-sm focus:outline-none focus:border-[#226B54]"
          />
          <input
            type="email"
            placeholder="Your email"
            value={requestEmail}
            onChange={(e) => setRequestEmail(e.target.value)}
            className="w-full rounded-full border border-[#DDE2DA] px-4 py-2 text-sm focus:outline-none focus:border-[#226B54]"
          />
          <textarea
            placeholder="Why do you want to use SNIFF?"
            value={requestReason}
            onChange={(e) => setRequestReason(e.target.value)}
            className="w-full rounded-2xl border border-[#DDE2DA] px-4 py-2 text-sm focus:outline-none focus:border-[#226B54]"
            rows={2}
          />
          <div className="flex gap-2">
            <button
              onClick={handleRequestAccess}
              className="flex-1 rounded-full bg-[#226B54] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#1a5a46]"
            >
              Submit
            </button>
            <button
              onClick={() => setShowRequestForm(false)}
              className="flex-1 rounded-full border border-[#DDE2DA] px-4 py-2 text-sm font-medium text-[#17231F] transition-colors hover:border-[#226B54]"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <div className="mt-6 pt-6 border-t border-[#DDE2DA] flex justify-center gap-6 text-xs text-[#5A6B64]">
        <a href="/privacy" className="hover:text-[#17231F] transition-colors">Privacy Policy</a>
        <a href="/security" className="hover:text-[#17231F] transition-colors">Security</a>
        <a href="/terms" className="hover:text-[#17231F] transition-colors">Terms of Service</a>
      </div>
    </div>
  );
}