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
  if (!user) return null;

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
    </div>
  );
}

export default ProfileSettings;
