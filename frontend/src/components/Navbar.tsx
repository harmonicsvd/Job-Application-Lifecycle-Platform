import { Settings, LogOut, Shield } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import Wordmark from './Wordmark';

interface NavbarProps {
  showSettings: boolean;
  onToggleSettings: () => void;
  onAdminClick?: () => void;
  currentView?: 'workspace' | 'admin';
}

function Navbar({ onToggleSettings, onAdminClick, currentView = 'workspace' }: NavbarProps) {
  const { user, logout } = useAuth();

  return (
    <nav className="absolute top-4 left-6 right-6 md:left-8 md:right-8 lg:left-12 lg:right-12 h-[68px] bg-[#F5F5F0]/90 backdrop-blur-sm rounded-full border border-[#DDE2DA]/50 shadow-sm flex items-center justify-between px-6 z-50">
      {/* Brand */}
      <Wordmark className="text-2xl" color="forest" />

      {/* Right side */}
      <div className="flex items-center gap-4">
        {/* Admin link */}
        {user?.is_admin && (
          <button
            onClick={onAdminClick}
            className={`inline-flex items-center gap-2 text-sm transition-colors ${
              currentView === 'admin'
                ? 'text-[#226B54] font-medium'
                : 'text-[#17231F] hover:text-[#226B54]'
            }`}
            title="Admin Dashboard"
          >
            <Shield className="w-4 h-4" />
            <span className="hidden sm:inline">Admin</span>
          </button>
        )}

        {/* User info */}
        {user && (
          <span className="text-sm text-[#17231F] hidden sm:block">
            {user.name || user.email}
          </span>
        )}

        {/* Logout */}
        {user && (
          <button
            onClick={logout}
            className="inline-flex items-center gap-2 text-sm text-[#17231F] hover:text-[#226B54] transition-colors"
            title="Logout"
          >
            <LogOut className="w-4 h-4" />
          </button>
        )}

        {/* Settings */}
        <button
          onClick={onToggleSettings}
          className="inline-flex items-center gap-2 text-sm text-[#17231F] hover:text-[#226B54] transition-colors"
        >
          <Settings className="w-4 h-4" />
          <span className="hidden sm:inline">Settings</span>
        </button>
      </div>
    </nav>
  );
}

export default Navbar;
