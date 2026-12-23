import { useState } from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

function GroqKeySettings() {
  const [groqKey, setGroqKey] = useState('');
  const [isUpdatingKey, setIsUpdatingKey] = useState(false);

  const getAuthHeaders = () => {
    const token = localStorage.getItem('token');
    return token ? { Authorization: `Bearer ${token}` } : {};
  };

  const handleUpdateGroqKey = async () => {
    if (!groqKey.trim()) return;

    setIsUpdatingKey(true);
    try {
      await axios.put(`${API_BASE_URL}/api/user/groq-key`, { groq_key: groqKey }, {
        headers: getAuthHeaders()
      });
      toast.success('Groq API key updated successfully', { duration: Infinity });
      setGroqKey('');
    } catch (error) {
      toast.error('Failed to update API key', { duration: Infinity });
    } finally {
      setIsUpdatingKey(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-text mb-1">Groq API Key</h3>
        <p className="text-sm text-text-light">
          Your API key is used for email classification. Get your key from{' '}
          <a
            href="https://console.groq.com/keys"
            target="_blank"
            rel="noopener noreferrer"
            className="text-accent hover:underline"
          >
            Groq Console
          </a>
        </p>
      </div>

      <div className="flex gap-2">
        <input
          type="password"
          value={groqKey}
          onChange={(e) => setGroqKey(e.target.value)}
          placeholder="Enter new API key"
          className="flex-1 px-3 py-2 border border-border rounded focus:outline-none focus:ring-2 focus:ring-accent"
        />
        <button
          onClick={handleUpdateGroqKey}
          disabled={isUpdatingKey || !groqKey.trim()}
          className="px-4 py-2 bg-accent text-white rounded-md hover:bg-accent/90 disabled:bg-gray-400 disabled:cursor-not-allowed"
        >
          {isUpdatingKey ? 'Updating...' : 'Update Key'}
        </button>
      </div>
    </div>
  );
}

export default GroqKeySettings;
