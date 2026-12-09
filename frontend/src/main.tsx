import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, useLocation, Routes, Route } from 'react-router-dom';
import './index.css';
import App from './App.tsx';
import { AuthProvider } from './contexts/AuthContext';
import PrivacyPolicy from './components/PrivacyPolicy';
import SecurityPage from './components/SecurityPage';
import TermsOfService from './components/TermsOfService';
import ReauthorizePage from './components/ReauthorizePage';
import { Toaster, ToastBar, toast } from 'react-hot-toast';
import { AlertCircle, CheckCircle2, X } from 'lucide-react';

// Component to handle Google verification before AuthProvider
function GoogleVerificationWrapper({ children }: { children: React.ReactNode }) {
  const location = useLocation();

  // Serve Google verification HTML file if path matches (with or without .html extension)
  if (location.pathname === '/google0a69f00bdfbdd9af.html' || location.pathname === '/google0a69f00bdfbdd9af') {
    return (
      <div style={{ padding: '20px' }}>
        google-site-verification: google0a69f00bdfbdd9af.html
      </div>
    );
  }

  return <>{children}</>;
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <GoogleVerificationWrapper>
        <Routes>
          <Route path="/privacy" element={<PrivacyPolicy />} />
          <Route path="/security" element={<SecurityPage />} />
          <Route path="/terms" element={<TermsOfService />} />
          <Route path="/reauthorize" element={<ReauthorizePage />} />
          <Route path="*" element={
            <AuthProvider>
              <App />
            </AuthProvider>
          } />
        </Routes>

        <Toaster
            position="top-right"
            toastOptions={{
              duration: 10000,
              style: {
                background: '#17231F',
                color: '#FFFFFF',
                borderRadius: '10px',
                padding: '14px 16px',
                maxWidth: '420px',
                width: 'min(420px, calc(100vw - 32px))',
              },
              success: {
                duration: 5000,
              },
              error: {
                duration: 10000,
              },
            }}
          >
            {(t) => (
              <ToastBar toast={t}>
                {() => (
                  <div className="flex items-start gap-2 w-full">

                    {/* Custom status icon */}
                    {t.type === 'error' ? (
                      <AlertCircle
                        size={21}
                        color="#F4B58E"
                        className="shrink-0 mt-0.5"
                      />
                    ) : t.type === 'success' ? (
                      <CheckCircle2
                        size={21}
                        color="#A8C7A7"
                        className="shrink-0 mt-0.5"
                      />
                    ) : null}

                    {/* Notification content */}
                    <div className="flex-1 min-w-0 text-left">

                      {/* Notification title */}
                      <p className="text-sm font-semibold text-white leading-tight">
                        {t.id.includes('gmail-quota')
                          ? 'Gmail quota exceeded'
                          : t.id.includes('groq-')
                          ? 'Groq quota exceeded'
                          : t.id.includes('network')
                          ? 'Network error'
                          : t.type === 'success'
                          ? 'Success'
                          : 'Error'}
                      </p>

                      {/* Notification description */}
                      <div className="text-xs text-white/70 mt-1 leading-tight text-left break-words">
                        {typeof t.message === 'function'
                          ? t.message(t)
                          : typeof t.message === 'string'
                          ? t.message
                          : String(t.message || '')}
                      </div>

                    </div>

                    {/* Close button */}
                    <button
                      type="button"
                      onClick={() => toast.dismiss(t.id)}
                      aria-label="Close notification"
                      className="shrink-0 text-white/60 hover:text-white transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
                    >
                      <X size={17} />
                    </button>

                  </div>
                )}
              </ToastBar>
            )}
          </Toaster>
      </GoogleVerificationWrapper>
    </BrowserRouter>
  </StrictMode>
);
