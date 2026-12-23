import { useState, useEffect } from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

interface SyncConfig {
  daysBack: number;
  maxResults: number;
}

interface SyncStatus {
  scheduler_running: boolean;
  last_sync: string | null;
  last_sync_status: string | null;
  last_sync_message: string | null;
  next_sync: string | null;
}

interface GmailSyncSettingsProps {
  config: SyncConfig;
  onSave: (config: SyncConfig) => void;
  syncStatus: SyncStatus | null;
}

function GmailSyncSettings({ config, onSave, syncStatus }: GmailSyncSettingsProps) {
  const [tempConfig, setTempConfig] = useState<SyncConfig>(config);
  const [groqKey, setGroqKey] = useState('');
  const [isUpdatingKey, setIsUpdatingKey] = useState(false);
  const [saved, setSaved] = useState(false);

  // Update temp config when config prop changes
  useEffect(() => {
    setTempConfig(config);
  }, [config]);

  const handleSave = () => {
    onSave(tempConfig);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000); // Reset after 2 seconds
  };

  const handleUpdateGroqKey = async () => {
    if (!groqKey.trim()) return;

    setIsUpdatingKey(true);
    try {
      await axios.put(`${API_BASE_URL}/api/user/groq-key`, { groq_key: groqKey });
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
        <h3 className="text-lg font-semibold text-text mb-1">Gmail Sync Configuration</h3>
        <p className="text-sm text-text-light">
          Configure how often and how many emails to sync from Gmail.
        </p>
      </div>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-text mb-2">
            Days Back
          </label>
          <input
            type="number"
            min="1"
            max="365"
            value={tempConfig.daysBack}
            onChange={(e) => setTempConfig({...tempConfig, daysBack: parseInt(e.target.value) || 1})}
            className="w-full max-w-xs px-3 py-2 border border-border rounded focus:outline-none focus:ring-2 focus:ring-accent"
          />
          <p className="text-xs text-text-light mt-1">
            Sync emails from the last {tempConfig.daysBack} days
          </p>
        </div>

        <div>
          <label className="block text-sm font-medium text-text mb-2">
            Maximum Emails
          </label>
          <input
            type="number"
            min="1"
            max="200"
            value={tempConfig.maxResults}
            onChange={(e) => setTempConfig({...tempConfig, maxResults: parseInt(e.target.value) || 1})}
            className="w-full max-w-xs px-3 py-2 border border-border rounded focus:outline-none focus:ring-2 focus:ring-accent"
          />
          <p className="text-xs text-text-light mt-1">
            Maximum {tempConfig.maxResults} emails to fetch per sync
          </p>
        </div>
      </div>

      {/* Scheduler Status */}
      {syncStatus && (
        <div className="p-4 bg-background rounded border border-border">
          <h4 className="text-sm font-medium text-text mb-3">Scheduler Status</h4>
          <div className="space-y-2 text-sm">
            <div className="flex items-center gap-2">
              <div className={`w-2 h-2 rounded-full ${syncStatus.scheduler_running ? 'bg-accent' : 'bg-gray-400'}`} />
              <span className="text-text-light">
                {syncStatus.scheduler_running ? 'Running' : 'Stopped'}
              </span>
            </div>
            {syncStatus.last_sync && (
              <p className="text-text-light">
                Last sync: {new Date(syncStatus.last_sync).toLocaleString()}
              </p>
            )}
            {syncStatus.next_sync && (
              <p className="text-text-light">
                Next sync: {new Date(syncStatus.next_sync).toLocaleString()}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Action Buttons */}
      <div className="pt-4 border-t border-border">
        <button
          onClick={handleSave}
          className={`px-4 py-2 text-white text-sm font-medium rounded hover:scale-105 active:scale-95 transition-all ${
            saved
              ? 'bg-green-600 hover:bg-green-700'
              : 'bg-accent hover:bg-accent/90'
          }`}
        >
          {saved ? 'Saved' : 'Save Changes'}
        </button>
      </div>
    </div>
  );
}

export default GmailSyncSettings;
