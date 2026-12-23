import axios from 'axios';
import { normalizeError } from '../utils/errorHandler';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Helper to get auth token
const getAuthHeaders = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

// Create axios instance
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

// Add response interceptor to normalize errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Normalize the error but still reject with the original error
    // The calling code can use normalizeError() to get the normalized version
    return Promise.reject(error);
  }
);

export const jobsApi = {
  // Get all job applications (limit=0 means no limit)
  getAllJobs: async () => {
    const response = await apiClient.get('/api/jobs', {
      headers: getAuthHeaders(),
      params: { limit: 0 }
    });
    return response.data;
  },

  // Sync Gmail
  syncGmail: async (daysBack = 7, maxResults = 50) => {
    const response = await apiClient.post(
      `/api/gmail/sync?days_back=${daysBack}&max_results=${maxResults}`,
      {},
      { headers: getAuthHeaders() }
    );
    return response.data;
  },

  // Get sync status
  getSyncStatus: async () => {
    const response = await apiClient.get('/api/jobs/sync-status', {
      headers: getAuthHeaders()
    });
    return response.data;
  },

  // Get user sync status (for async sync polling)
  getUserSyncStatus: async () => {
    const response = await apiClient.get('/api/gmail/sync-status', {
      headers: getAuthHeaders()
    });
    return response.data;
  },

  // Update job status (uses PATCH)
  updateJobStatus: async (id, status) => {
    const response = await apiClient.patch(`/api/jobs/${id}`,
      { status },
      { headers: getAuthHeaders() }
    );
    return response.data;
  },

  // Delete job application
  deleteJob: async (id) => {
    const response = await apiClient.delete(`/api/jobs/${id}`, {
      headers: getAuthHeaders()
    });
    return response.data;
  },

  // Create new job application
  createJob: async (jobData) => {
    const response = await apiClient.post('/api/jobs/', jobData, {
      headers: getAuthHeaders()
    });
    return response.data;
  },

  // Get job stats (total + per-status counts)
  getJobStats: async () => {
    const response = await apiClient.get('/api/jobs/stats', {
      headers: getAuthHeaders()
    });
    return response.data;
  },

  // Get current user
  getMe: async () => {
    const response = await apiClient.get('/api/auth/me', {
      headers: getAuthHeaders()
    });
    return response.data;
  },
};