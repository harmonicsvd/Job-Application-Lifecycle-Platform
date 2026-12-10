import { useState, useEffect } from 'react';
import { Shield, Check, X, Clock } from 'lucide-react';

interface AccessRequest {
  id: number;
  name: string;
  email: string;
  status: 'pending' | 'approved' | 'rejected';
  created_at: string;
}

function AdminDashboard() {
  const [requests, setRequests] = useState<AccessRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'pending' | 'approved' | 'rejected'>('all');

  useEffect(() => {
    fetchRequests();
  }, []);

  const fetchRequests = async () => {
    try {
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
      const response = await fetch(`${API_BASE_URL}/api/access/requests`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      if (response.ok) {
        const data = await response.json();
        setRequests(data);
      }
    } catch (error) {
      console.error('Error fetching requests:', error);
    } finally {
      setLoading(false);
    }
  };

  const updateStatus = async (id: number, status: 'approved' | 'rejected') => {
    try {
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
      const response = await fetch(`${API_BASE_URL}/api/access/requests/${id}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ status })
      });

      if (response.ok) {
        fetchRequests(); // Refresh list
      }
    } catch (error) {
      console.error('Error updating status:', error);
    }
  };

  const filteredRequests = requests.filter(req => 
    filter === 'all' || req.status === filter
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-[#226B54]"></div>
      </div>
    );
  }

  return (
    <div className="w-full px-6 md:px-12 lg:px-16 pt-24 pb-3">
      <header className="mb-6">
        <p className="text-xs font-medium text-[#5A6B64] uppercase tracking-widest mb-1">
          ADMIN / ACCESS REQUESTS
        </p>
        <h1 className="text-5xl font-extrabold font-display text-[#17231F] mb-1 tracking-tight -ml-1.5">
          Access Requests<span className="text-[#A8C7A7]">.</span>
        </h1>
        <p className="text-lg text-[#5A6B64]">
          Manage user access requests.
        </p>
      </header>

      {/* Filters */}
      <div className="mb-6 flex gap-2">
        {(['all', 'pending', 'approved', 'rejected'] as const).map((status) => (
          <button
            key={status}
            onClick={() => setFilter(status)}
            className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
              filter === status
                ? 'bg-[#226B54] text-white'
                : 'bg-white text-[#17231F] hover:bg-[#F5F5F0] border border-[#DDE2DA]/50'
            }`}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </button>
        ))}
      </div>

      {/* Requests Table */}
      <div className="bg-white rounded border border-[#DDE2DA]/50 overflow-hidden">
        <table className="min-w-full">
          <thead className="bg-[#F5F5F0]">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase">Name</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase">Email</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase">Status</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase">Date</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-[#5A6B64] uppercase">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#DDE2DA]/50">
            {filteredRequests.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-6 py-12 text-center text-[#5A6B64]">
                  No requests found
                </td>
              </tr>
            ) : (
              filteredRequests.map((request) => (
                <tr key={request.id} className="hover:bg-[#F5F5F0]/50">
                  <td className="px-6 py-4 text-sm font-medium text-[#17231F]">{request.name}</td>
                  <td className="px-6 py-4 text-sm text-[#5A6B64]">{request.email}</td>
                  <td className="px-6 py-4">
                    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium ${
                      request.status === 'pending'
                        ? 'bg-yellow-100 text-yellow-800'
                        : request.status === 'approved'
                        ? 'bg-green-100 text-green-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {request.status === 'pending' && <Clock className="w-3 h-3" />}
                      {request.status === 'approved' && <Check className="w-3 h-3" />}
                      {request.status === 'rejected' && <X className="w-3 h-3" />}
                      {request.status.charAt(0).toUpperCase() + request.status.slice(1)}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-[#5A6B64]">
                    {new Date(request.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4">
                    {request.status === 'pending' && (
                      <div className="flex gap-2">
                        <button
                          onClick={() => updateStatus(request.id, 'approved')}
                          className="px-3 py-1.5 text-xs font-medium text-white bg-[#226B54] rounded hover:bg-[#1A523F] transition-colors"
                        >
                          Approve
                        </button>
                        <button
                          onClick={() => updateStatus(request.id, 'rejected')}
                          className="px-3 py-1.5 text-xs font-medium text-white bg-[#E57373] rounded hover:bg-[#C62828] transition-colors"
                        >
                          Reject
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default AdminDashboard;
