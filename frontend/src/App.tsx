import { useState, useEffect, useMemo, useRef } from 'react';
import { jobsApi } from './api/jobs';
import { RefreshCw, Trash2, ChevronDown } from 'lucide-react';
import Navbar from './components/Navbar';
import SettingsModal from './components/SettingsModal';
import AddApplicationModal from './components/AddApplicationModal';
import AdminDashboard from './components/AdminDashboard';
import { useAuth } from './contexts/AuthContext';
import StoryScene from './components/StoryScene';
import toast from 'react-hot-toast';
import { normalizeError, getToastConfig } from './utils/errorHandler';

interface SyncStatus {
  last_sync: string | null;
  last_sync_status: string | null;
  last_sync_message: string | null;
  last_sync_error: string | null;
  last_sync_error_type: string | null;
  last_sync_error_subtype: string | null;
  next_sync: string | null;
  scheduler_running: boolean;
}

interface Job {
  id: number;
  company: string;
  role: string;
  status: string;
  application_date: string;
  interview_date?: string;
}

function App() {
  const { user, loading: authLoading, hasGroqKey, setShowSetupModal } = useAuth();

  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobStats, setJobStats] = useState({ total: 0, Applied: 0, Interviewing: 0, Offer: 0, Rejected: 0, Withdrawn: 0 });
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [syncCompleted, setSyncCompleted] = useState(false);
  const [settingsChanged, setSettingsChanged] = useState(false);
  const [syncStatus, setSyncStatus] = useState<SyncStatus | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [filter, setFilter] = useState('All');
  const [syncConfig, setSyncConfig] = useState({
    daysBack: 1,
    maxResults: 100
  });
  const [showAddModal, setShowAddModal] = useState(false);
  const [showAdminDashboard, setShowAdminDashboard] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const [currentPage, setCurrentPage] = useState(1);
  const previousSyncStatusRef = useRef(null);
  const [itemsPerPage] = useState(10);
  
  // Async sync state
  const [syncProgress, setSyncProgress] = useState('0/0');
  const [syncMessage, setSyncMessage] = useState('');

  // Define fetchJobs BEFORE using it
  const fetchJobs = async () => {
    try {
      setLoading(true);
      const data = await jobsApi.getAllJobs();
      setJobs(data);
      try {
        const stats = await jobsApi.getJobStats();
        setJobStats(stats);
      } catch (statsError) {
        console.error('Error fetching job stats:', statsError);
      }
    } catch (error) {
      console.error('Error fetching jobs:', error as any);
    } finally {
      setLoading(false);
    }
  };

  // Load saved config on mount
  useEffect(() => {
    const savedConfig = localStorage.getItem('syncConfig');
    if (savedConfig) {
      setSyncConfig(JSON.parse(savedConfig));
    }
    if (user) {
      fetchJobs();
    }
  }, [user]);

  // Save config when it changes
  useEffect(() => {
    localStorage.setItem('syncConfig', JSON.stringify(syncConfig));
  }, [syncConfig]);

  // Only fetch sync status when user is authenticated
  useEffect(() => {
    if (!user) return;

    const fetchSyncStatus = async () => {
      try {
        const status = await jobsApi.getSyncStatus();
        const previousStatus = previousSyncStatusRef.current;

        // Detect status changes and show toasts
        if (previousStatus) {
          // Scheduler started running
          if (previousStatus.last_sync_status !== 'running' && status.last_sync_status === 'running') {
            toast.success('Automatic sync started', {
              id: 'scheduler-started',
              duration: Infinity,
            });
          }
          // Scheduler failed
          else if (previousStatus.last_sync_status === 'running' && status.last_sync_status === 'failed') {
            const errorMessage = status.last_sync_error || 'Automatic sync failed';
            toast.error(errorMessage, {
              id: 'scheduler-failed',
              duration: Infinity,
            });
          }
          // Scheduler succeeded
          else if (previousStatus.last_sync_status === 'running' && status.last_sync_status === 'success') {
            toast.success(status.last_sync_message || 'Automatic sync completed', {
              id: 'scheduler-success',
              duration: Infinity,
            });
          }
        }

        setSyncStatus(status);
        previousSyncStatusRef.current = status;

        // Reflect this user's sync progress (manual or scheduled) on the button
        try {
          const userStatus = await jobsApi.getUserSyncStatus();
          if (userStatus.status === 'processing') {
            setSyncing(true);
            setSyncProgress(userStatus.progress || '0/0');
            setSyncMessage(userStatus.message || 'Syncing...');
          } else if (userStatus.status === 'completed' || userStatus.status === 'error') {
            setSyncing(false);
            setSyncProgress('0/0');
            setSyncMessage('');
          }
        } catch (userStatusError) {
          console.error('Error fetching user sync status:', userStatusError);
        }
      } catch (error) {
        console.error('Error fetching sync status:', error as any);
      }
    };
    fetchSyncStatus();
    // Refresh sync status every 30 seconds
    const interval = setInterval(fetchSyncStatus, 30000);
    return () => clearInterval(interval);
  }, [user]);

  // Close modal on Escape key
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape' && showSettings) {
        setShowSettings(false);
      }
    };
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [showSettings]);

  // Calculate filteredJobs BEFORE early returns
  const filteredJobs = jobs.filter(job => {
    const matchesStatus = filter === 'All' || job.status === filter;
    const matchesSearch = searchQuery === '' || 
      job.company.toLowerCase().includes(searchQuery.toLowerCase()) ||
      job.role.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesStatus && matchesSearch;
  });

  // Calculate pagination with useMemo BEFORE early returns
  const paginationData = useMemo(() => {
    const indexOfLastItem = currentPage * itemsPerPage;
    const indexOfFirstItem = indexOfLastItem - itemsPerPage;
    const currentJobs = filteredJobs.slice(indexOfFirstItem, indexOfLastItem);
    const totalPages = Math.ceil(filteredJobs.length / itemsPerPage);
    
    return {
      indexOfFirstItem,
      indexOfLastItem,
      currentJobs,
      totalPages
    };
  }, [currentPage, itemsPerPage, filteredJobs]);

  const { indexOfFirstItem, indexOfLastItem, currentJobs, totalPages } = paginationData;

  // Reset page when filter or search changes
  useEffect(() => {
    setCurrentPage(1);
  }, [filter, searchQuery]);

  // Show loading state while checking auth
  if (authLoading) {
    return <div className="min-h-screen bg-background flex items-center justify-center">Loading...</div>;
  }

  // Redirect to login if not authenticated
  if (!user) {
    return <StoryScene />;
  }

  const handleSync = async () => {
    // Check if user has Groq key before syncing
    if (!hasGroqKey) {
      setShowSetupModal(true);
      toast.error('Please add your Groq API key to sync emails', {
        id: 'no-groq-key',
        duration: Infinity,
      });
      return;
    }

    try {
      setSyncing(true);
      setSyncCompleted(false);
      setSyncProgress('0/0');
      setSyncMessage('Starting sync...');
      toast.dismiss('sync-start-error');

      // Start async sync
      const response = await jobsApi.syncGmail(syncConfig.daysBack, syncConfig.maxResults);
      console.log('Sync started:', response);

      // Start polling for status
      const pollInterval = setInterval(async () => {
        try {
          const status = await jobsApi.getUserSyncStatus();
          console.log('Sync status:', status);
          console.log('Status.message:', status.message);
          console.log('Status.error:', status.error);
          
          setSyncProgress(status.progress || '0/0');
          setSyncMessage(status.message || 'Processing...');

          if (status.status === 'completed') {
            clearInterval(pollInterval);
            setSyncing(false);
            setSyncCompleted(settingsChanged);
            setSettingsChanged(false);
            setSyncMessage('');
            await fetchJobs();
            toast.dismiss('sync-start-error');
            toast.success(status.message || 'Sync completed successfully!', {
              id: 'gmail-sync-success',
              duration: Infinity,
            });
          } else if (status.status === 'error') {
            clearInterval(pollInterval);
            setSyncing(false);
            setSyncMessage('');
            const errorMessage = status.message || status.error || 'Sync failed';
            console.log('Showing error toast:', errorMessage);
            toast.error(errorMessage, {
              id: 'gmail-sync-error',
              duration: Infinity,
            });
          }
        } catch (error) {
          console.error('Error polling sync status:', error);
          clearInterval(pollInterval);
          setSyncing(false);
          setSyncMessage('');
          toast.error('Failed to check sync status', {
            id: 'poll-error',
            duration: Infinity,
          });
        }
      }, 2000);

    } catch (error) {
      console.error('Sync failed:', error);
      toast.error('Failed to start sync', {
        id: 'sync-start-error',
        duration: Infinity,
      });
      setSyncing(false);
      setSyncMessage('');
    }
  };

  const handleStatusChange = async (id, newStatus) => {
    try {
      await jobsApi.updateJobStatus(id, newStatus);
      await fetchJobs();
    } catch (error) {
      console.error('Error updating status:', error as any);
      const normalizedError = normalizeError(error as any) as any;
      toast.error(normalizedError.message || 'Failed to update status. Please try again.', { duration: Infinity });
    }
  };

  const handleSaveConfig = (newConfig) => {
    setSyncConfig(newConfig);
    setSettingsChanged(true); // Mark that settings were changed
    // localStorage will update automatically via useEffect
  };

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this application?')) return;

    try {
      await jobsApi.deleteJob(id);
      await fetchJobs();
      toast.success('Application deleted successfully', { duration: Infinity });
    } catch (error) {
      console.error('Error deleting job:', error as any);
      const normalizedError = normalizeError(error as any) as any;
      toast.error(normalizedError.message || 'Failed to delete application. Please try again.', { duration: Infinity });
    }
  };

  const handleAddApplication = async (jobData) => {
    try {
      await jobsApi.createJob(jobData);
      await fetchJobs();
      toast.success('Application added successfully', { duration: Infinity });
    } catch (error) {
      console.error('Error adding application:', error as any);
      const normalizedError = normalizeError(error as any) as any;
      toast.error(normalizedError.message || 'Failed to add application. Please try again.', { duration: Infinity });
    }
  };

  const handlePreviousPage = () => {
    setCurrentPage(prev => Math.max(prev - 1, 1));
  };

  const handleNextPage = () => {
    setCurrentPage(prev => Math.min(prev + 1, totalPages));
  };

  const handlePageChange = (page) => {
    setCurrentPage(page);
  };

  const statusOptions = ['Applied', 'Interviewing', 'Offer', 'Rejected', 'Withdrawn'];
  const filterOptions = ['All', 'Applied', 'Interviewing', 'Offer', 'Rejected', 'Withdrawn'];

  return (
    <div className="min-h-screen bg-[#F5F5F0]">
      <Navbar
        showSettings={showSettings}
        onToggleSettings={() => setShowSettings(!showSettings)}
        onAdminClick={() => setShowAdminDashboard(!showAdminDashboard)}
        isAdmin={user?.is_admin}
      />

      <div className="w-full px-6 md:px-12 lg:px-16 pt-24 pb-3">
        {/* Workspace Header */}
        <header className="mb-4 flex items-start justify-between gap-8">
          {/* Left Group */}
          <div className="flex-1">
            <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-widest mb-1">
              OVERVIEW / 2026
            </p>
            <h1 className="text-5xl font-extrabold font-display text-[#17231F] mb-1 tracking-tight -ml-1.5">
              Your Workspace<span className="text-[#A8C7A7]">.</span>
            </h1>
            <p className="text-lg text-[#5A6B64]">
              A clearer view of your job search.
            </p>
          </div>
          
          {/* Right Group - Sync */}
          <div className="flex flex-col items-end gap-3 min-w-[220px]">
            <button
              onClick={handleSync}
              disabled={syncing}
              className={`inline-flex items-center gap-2 px-5 py-2.5 text-white text-sm font-medium rounded transition-all ${
                syncing
                  ? 'bg-accent/70 cursor-not-allowed'
                  : syncCompleted
                  ? 'bg-green-600 hover:bg-green-700'
                  : 'bg-accent hover:bg-accent/90 hover:scale-105 active:scale-95'
              }`}
            >
              <RefreshCw className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} />
              {syncing ? 'Syncing...' : syncCompleted ? 'Saved' : 'Sync Gmail'}
            </button>
            
            {/* Sync Progress */}
            {syncing && syncMessage && (
              <div className="text-xs text-text-light">
                {syncMessage} ({syncProgress})
              </div>
            )}
            
            {/* Scheduler Status - Single Line */}
            <div className="flex items-center justify-end gap-2 text-xs text-text-light">
              <div className={`w-1.5 h-1.5 rounded-full ${syncStatus?.scheduler_running ? 'bg-accent' : 'bg-gray-400'}`} />
              <span>{syncStatus?.scheduler_running ? 'Running' : 'Stopped'}</span>
              {syncStatus?.next_sync && (
                <>
                  <span className="text-text-light/50">·</span>
                  <span>
                    Next: {new Date(syncStatus?.next_sync).toLocaleDateString()} {new Date(syncStatus?.next_sync).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                  </span>
                </>
              )}
            </div>
          </div>
        </header>

        {/* Statistics */}
        <div className="mb-6 grid grid-cols-5 gap-6 py-3 border-b border-[#DDE2DA]/50">
          <div>
            <p className="text-3xl font-extrabold font-display text-[#17231F]">{jobStats.total}</p>
            <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-wider mt-1">Total</p>
          </div>
          <div>
            <p className="text-3xl font-extrabold font-display text-[#17231F]">{jobStats.Applied}</p>
            <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-wider mt-1">Applied</p>
          </div>
          <div>
            <p className="text-3xl font-extrabold font-display text-[#226B54]">{jobStats.Interviewing}</p>
            <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-wider mt-1">Interviewing</p>
          </div>
          <div>
            <p className="text-3xl font-extrabold font-display text-[#226B54]">{jobStats.Offer}</p>
            <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-wider mt-1">Offers</p>
          </div>
          <div>
            <p className="text-3xl font-extrabold font-display text-[#E57373]">{jobStats.Rejected}</p>
            <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-wider mt-1">Rejected</p>
          </div>
        </div>

        {/* Applications Section */}
        <div className="mb-4">
          {/* Filters + Search + Add Application */}
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between border-b border-[#DDE2DA]/50 mb-4">
            {/* Left: Status Filters */}
            <div className="flex min-w-0 gap-6 overflow-x-auto">
              {filterOptions.map((status) => (
                <button
                  key={status}
                  onClick={() => setFilter(status)}
                  className={`h-11 shrink-0 border-b-2 text-sm font-medium transition-colors
                    focus-visible:outline-2 focus-visible:outline-[#226B54]
                    ${
                      filter === status
                        ? 'text-[#17231F] border-[#226B54]'
                        : 'text-[#5A6B64] border-transparent hover:text-[#17231F]'
                    }`}
                >
                  {status}
                </button>
              ))}
            </div>

            {/* Right: Search + Add Application */}
            <div className="flex items-center gap-2 pb-3 lg:pb-0">
              {/* Search Input - No Underline */}
              <div className="relative w-64 border-b border-transparent focus-within:border-[#226B54] transition-colors">
                <div className="absolute left-2 top-1/2 -translate-y-1/2 text-[#5A6B64]/60 pointer-events-none">
                  <svg
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <circle cx="11" cy="11" r="8" />
                    <path d="m21 21-4.35-4.35" />
                  </svg>
                </div>

                <input
                  type="text"
                  placeholder="Search company or role"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  aria-label="Search applications"
                  className="search-input w-full pl-8 pr-2 py-2 bg-transparent border-0 rounded-none text-sm text-[#17231F] placeholder:text-[#5A6B64]/50 outline-none focus:outline-none focus:ring-0"
                />
              </div>

              {/* Add Application Button */}
              <button
                onClick={() => setShowAddModal(true)}
                className="shrink-0 whitespace-nowrap px-4 py-2 bg-[#226B54] text-white text-sm font-medium rounded-md hover:bg-[#1A523F] transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#226B54]"
              >
                +
              </button>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-12 text-[#17231F]">Loading...</div>
        ) : (
          <div className="bg-white rounded border border-[#DDE2DA]/50 overflow-hidden">
            <div className="max-h-[500px] overflow-y-auto">
              <table className="min-w-full table-fixed">
                <thead className="bg-[#F5F5F0] sticky top-0">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase w-[30%]">Company</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase w-[30%]">Role</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase w-[15%]">Status</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase w-[15%]">Date</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase w-[10%]">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#DDE2DA]/50">
                  {currentJobs.map((job) => (
                    <tr key={job.id} className="hover:bg-[#F5F5F0]/50">
                      <td className="px-4 py-3 text-sm font-medium text-[#17231F] truncate" title={job.company}>
                        {job.company}
                      </td>
                      <td className="px-4 py-3 text-sm text-[#5A6B64] truncate" title={job.role}>
                        {job.role}
                      </td>
                      <td className="px-4 py-3 text-sm">
                        <div className="relative inline-block w-32">
                          <select
                            value={job.status}
                            onChange={(e) => handleStatusChange(job.id, e.target.value)}
                            className={`w-full appearance-none pr-8 py-1.5 px-3 rounded-md text-xs font-medium cursor-pointer focus:outline-none focus:ring-2 focus:ring-[#226B54] focus:ring-offset-1 ${
                              job.status === 'Applied' ? 'bg-[#A8C7A7]/20 text-[#226B54]' :
                              job.status === 'Interviewing' ? 'bg-[#A8C7A7]/20 text-[#226B54]' :
                              job.status === 'Offer' ? 'bg-[#A8C7A7]/20 text-[#226B54]' :
                              job.status === 'Rejected' ? 'bg-[#E57373]/20 text-[#E57373]' :
                              'bg-gray-200/20 text-gray-600'
                            }`}
                          >
                            {statusOptions.map((status) => (
                              <option key={status} value={status}>{status}</option>
                            ))}
                          </select>
                          <ChevronDown className="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-[#5A6B64] pointer-events-none" />
                        </div>
                      </td>
                      <td className="px-4 py-3 text-sm text-[#5A6B64] whitespace-nowrap">
                        {job.application_date ? new Date(job.application_date).toLocaleDateString() : 'N/A'}
                      </td>
                      <td className="px-4 py-3 text-sm">
                        <button
                          onClick={() => handleDelete(job.id)}
                          className="text-[#E57373] hover:opacity-80"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {filteredJobs.length > itemsPerPage && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-[#DDE2DA]/50 bg-[#F5F5F0]/50">
                <div className="text-sm text-[#5A6B64]">
                  Showing {indexOfFirstItem + 1}-{Math.min(indexOfLastItem, filteredJobs.length)} of {filteredJobs.length}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={handlePreviousPage}
                    disabled={currentPage === 1}
                    className="px-3 py-1 text-sm border border-[#DDE2DA]/50 rounded hover:bg-[#F5F5F0] disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Previous
                  </button>
                  <div className="flex gap-1">
                    {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                      <button
                        key={page}
                        onClick={() => handlePageChange(page)}
                        className={`px-3 py-1 text-sm border rounded ${
                          currentPage === page
                            ? 'bg-[#226B54] text-white border-[#226B54]'
                            : 'border-[#DDE2DA]/50 hover:bg-[#F5F5F0]'
                        }`}
                      >
                        {page}
                      </button>
                    ))}
                  </div>
                  <button
                    onClick={handleNextPage}
                    disabled={currentPage === totalPages}
                    className="px-3 py-1 text-sm border border-[#DDE2DA]/50 rounded hover:bg-[#F5F5F0] disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}

            {filteredJobs.length === 0 && (
              <div className="text-center py-12 text-[#5A6B64]">
                {searchQuery
                  ? `No applications matching "${searchQuery}"`
                  : filter === 'All'
                  ? 'No job applications found. Click "Sync Gmail" to fetch your applications.'
                  : `No applications with status "${filter}"`
                }
              </div>
            )}
          </div>
        )}
      </div>
      <SettingsModal 
  isOpen={showSettings} 
  onClose={() => setShowSettings(false)} 
  syncStatus={syncStatus}
  syncConfig={syncConfig}
  onSaveConfig={handleSaveConfig}
  user={user}
/>
      <AddApplicationModal
        isOpen={showAddModal}
        onClose={() => setShowAddModal(false)}
        onAdd={handleAddApplication}
      />
      {showAdminDashboard && (
        <div className="fixed inset-0 bg-[#F5F5F0] z-50 overflow-auto">
          <div className="px-6 md:px-12 lg:px-16 pt-24 pb-3">
            <button
              onClick={() => setShowAdminDashboard(false)}
              className="mb-4 inline-flex items-center gap-2 text-sm text-[#17231F] hover:text-[#226B54]"
            >
              ← Back to Workspace
            </button>
            <AdminDashboard />
          </div>
        </div>
      )}
    </div>
  );
}

export default App;