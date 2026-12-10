import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useRef,
  ReactNode
} from 'react';
import { useLocation } from 'react-router-dom';
import axios from 'axios';
import SetupModal from '../components/SetupModal';

import { jobsApi } from '../api/jobs';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

interface User {
  id: number;
  email: string;
  name?: string;
  picture?: string;
  created_at?: string;
  is_admin?: boolean;  
}
interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (token: string) => Promise<User>;
  logout: () => void;
  hasGroqKey: boolean;
  saveGroqKey: (key: string) => Promise<void>;
  setShowSetupModal: (show: boolean) => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

// Helper to get auth headers
const getAuthHeaders = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [showSetupModal, setShowSetupModal] = useState(false);
  const [hasGroqKey, setHasGroqKey] = useState(false);

  const authRequest = useRef(0);

  // Check if user has Groq API key configured
  const checkGroqKey = useCallback(async () => {
    const location = window.location;
    const publicPages = ['/privacy', '/security', '/terms'];
    
    // Don't check Groq key on public pages
    if (publicPages.includes(location.pathname)) {
      return;
    }

    try {
      const response = await axios.get<{ has_key: boolean }>(`${API_BASE_URL}/api/user/has-groq-key`, {
        headers: getAuthHeaders()
      });
      setHasGroqKey(response.data.has_key);
      if (!response.data.has_key) {
        setShowSetupModal(true);
      }
    } catch (error) {
      console.error('Failed to check Groq key:', error);
      // If we can't check the key (401, network error, etc.), assume no key and show setup modal
      setHasGroqKey(false);
      setShowSetupModal(true);
    }
  }, []);

  // Save user's Groq API key
  const saveGroqKey = useCallback(async (key: string) => {
    try {
      await axios.put(`${API_BASE_URL}/api/user/groq-key`, { groq_key: key }, {
        headers: getAuthHeaders()
      });
      setHasGroqKey(true);
      setShowSetupModal(false);
    } catch (error) {
      throw error;
    }
  }, []);

  // Check whether a previously authenticated session exists
  useEffect(() => {
    const requestId = ++authRequest.current;

    // Check for OAuth callback token in URL
    const urlParams = new URLSearchParams(window.location.search);
    const urlToken = urlParams.get('token');

    if (urlToken) {
      // Store the token and remove it from URL
      localStorage.setItem('token', urlToken);
      try {
        const cleanUrl = window.location.pathname + window.location.search.replace(/[?&]token=[^&]+/, '').replace(/^&/, '?');
        window.history.replaceState({}, document.title, cleanUrl || window.location.pathname);
      } catch (e) {
        // Fallback: just reload without token if replaceState fails
        window.location.href = window.location.pathname;
      }
    }

    const token = localStorage.getItem('token');

    if (!token) {
      setLoading(false);
      return;
    }

    const restoreSession = async () => {
      try {
        const userData = await jobsApi.getMe();

        if (requestId === authRequest.current) {
          setUser(userData);
          // Check for Groq key after session restore
          await checkGroqKey();
        }
      } catch (error) {
        if (requestId === authRequest.current) {
          localStorage.removeItem('token');
          setUser(null);
        }
      } finally {
        if (requestId === authRequest.current) {
          setLoading(false);
        }
      }
    };

    restoreSession();

    return () => {
      authRequest.current++;
    };
  }, [checkGroqKey]);

  // Authenticate a newly logged-in user
  const login = useCallback(async (token: string): Promise<User> => {
    const requestId = ++authRequest.current;

    setLoading(true);
    setUser(null);
    localStorage.setItem('token', token);

    try {
      const userData = await jobsApi.getMe();

      if (requestId === authRequest.current) {
        setUser(userData);
        // Check for Groq key after login
        await checkGroqKey();
      }

      return userData;
    } catch (error) {
      if (requestId === authRequest.current) {
        localStorage.removeItem('token');
        setUser(null);
      }

      throw error;
    } finally {
      if (requestId === authRequest.current) {
        setLoading(false);
      }
    }
  }, [checkGroqKey]);

  const logout = useCallback(() => {
    authRequest.current++;
    localStorage.removeItem('token');
    setUser(null);
    setHasGroqKey(false);
    setShowSetupModal(false);
    setLoading(false);
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, loading, login, logout, hasGroqKey, saveGroqKey, setShowSetupModal }}
    >
      {children}
      {showSetupModal && (
        <SetupModal
          isOpen={showSetupModal}
          onClose={() => setShowSetupModal(false)}
          onSave={saveGroqKey}
        />
      )}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
