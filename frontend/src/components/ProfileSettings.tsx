import { useState } from 'react';
import { Trash2, AlertTriangle } from 'lucide-react';

interface User {
  id: number;
  email: string;
  name?: string;
  picture?: string;
  created_at?: string;
  [key: string]: any;
}

interface ProfileSettingsProps {
  user: User | null;
}

function ProfileSettings({ user }: ProfileSettingsProps) {
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);

  if (!user) return null;

  const handleDeleteAccount = async () => {
    setIsDeleting(true);
    try {
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
      const response = await fetch(`${API_BASE_URL}/api/user/delete-account`, {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (response.ok) {
        // Clear local storage and redirect
        localStorage.removeItem('token');
        window.location.href = '/';
      } else {
        const error = await response.json();
        alert(error.detail || 'Failed to delete account');
      }
    } catch (error) {
      alert('Error deleting account');
    } finally {
      setIsDeleting(false);
      setShowDeleteModal(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        {user.picture && (
          <img
            src={user.picture}
            alt={user.name}
            className="w-16 h-16 rounded-full"
          />
        )}
        <div>
          <h3 className="text-lg font-semibold text-text">{user.name}</h3>
          <p className="text-sm text-text-light">{user.email}</p>
        </div>
      </div>

      <div className="border-t border-border pt-6">
        <h4 className="text-sm font-medium text-text mb-3">Account Details</h4>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-text-light">Account Type</span>
            <span className="text-text">Google OAuth</span>
          </div>
          <div className="flex justify-between">
            <span className="text-text-light">Joined</span>
            <span className="text-text">
              {user.created_at ? new Date(user.created_at).toLocaleDateString() : 'N/A'}
            </span>
          </div>
        </div>
      </div>

      <div className="border-t border-border pt-6">
        <h4 className="text-sm font-medium text-text mb-3">Connected Services</h4>
        <div className="space-y-2 text-sm">
          <div className="flex items-center justify-between">
            <span className="text-text-light">Gmail</span>
            <span className="text-accent">Connected</span>
          </div>
        </div>
      </div>

      <div className="border-t border-border pt-6">
        <h4 className="text-sm font-medium text-text mb-3">Danger Zone</h4>
        <button
          onClick={() => setShowDeleteModal(true)}
          className="flex items-center gap-2 px-4 py-2 text-sm text-red-600 hover:bg-red-50 rounded-lg transition-colors"
        >
          <Trash2 className="w-4 h-4" />
          Delete Account
        </button>
      </div>

      {showDeleteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
          <div className="bg-surface rounded-lg border border-border p-6 max-w-md w-full">
            <div className="flex items-center gap-3 mb-4">
              <AlertTriangle className="w-6 h-6 text-red-600" />
              <h3 className="text-lg font-semibold text-text">Delete Account</h3>
            </div>
            <p className="text-sm text-text-light mb-6">
              This will permanently delete your account and all your job application data. This action cannot be undone.
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setShowDeleteModal(false)}
                className="px-4 py-2 text-sm font-medium text-text hover:bg-border rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteAccount}
                disabled={isDeleting}
                className="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors disabled:opacity-50"
              >
                {isDeleting ? 'Deleting...' : 'Delete Account'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default ProfileSettings;
