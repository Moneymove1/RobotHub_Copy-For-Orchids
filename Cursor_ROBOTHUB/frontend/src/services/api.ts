/**
 * API Service
 * Axios-based HTTP client with interceptors
 */
import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse, InternalAxiosRequestConfig } from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
  expiresIn: number;
}

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Request interceptor
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const tokensStr = localStorage.getItem('authTokens');
    if (tokensStr) {
      try {
        const tokens: AuthTokens = JSON.parse(tokensStr);
        if (tokens.accessToken) {
          config.headers.Authorization = `Bearer ${tokens.accessToken}`;
        }
      } catch {
        // Invalid tokens, ignore
      }
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error) => {
    const originalRequest = error.config;

    // Handle 401 Unauthorized
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const tokensStr = localStorage.getItem('authTokens');
        if (tokensStr) {
          const tokens: AuthTokens = JSON.parse(tokensStr);
          if (tokens.refreshToken) {
            // Try to refresh token
            const response = await axios.post(`${API_URL}/auth/refresh-token`, {
              refreshToken: tokens.refreshToken,
            });

            const newTokens: AuthTokens = response.data;
            localStorage.setItem('authTokens', JSON.stringify(newTokens));

            // Update header and retry
            api.defaults.headers.common['Authorization'] = `Bearer ${newTokens.accessToken}`;
            originalRequest.headers['Authorization'] = `Bearer ${newTokens.accessToken}`;

            return api(originalRequest);
          }
        }
      } catch (refreshError) {
        // Refresh failed, clear tokens
        localStorage.removeItem('authTokens');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }

      // No refresh token, redirect to login
      localStorage.removeItem('authTokens');
      window.location.href = '/login';
    }

    return Promise.reject(error);
  }
);

// API service with typed methods
export const apiService = {
  get: <T = any>(url: string, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> =>
    api.get<T>(url, config),

  post: <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> =>
    api.post<T>(url, data, config),

  put: <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> =>
    api.put<T>(url, data, config),

  patch: <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> =>
    api.patch<T>(url, data, config),

  delete: <T = any>(url: string, config?: AxiosRequestConfig): Promise<AxiosResponse<T>> =>
    api.delete<T>(url, config),

  // Auth specific methods
  forgotPassword: (email: string) => api.post('/auth/forgot-password', { email }),

  resetPassword: (token: string, password: string) => api.post('/auth/reset-password', { token, password }),

  // Finance
  getInvoices: () => api.get('/finance/invoices'),
  getSubscription: () => api.get('/finance/subscription'),
  downloadInvoice: (id: string) => api.get(`/finance/invoices/${id}/download`, { responseType: 'blob' }),
  cancelSubscription: () => api.post('/finance/subscription/cancel'),

  // Analytics
  getAnalytics: (period: string) => api.get(`/analytics/performance?period=${period}`),
  getPairPerformance: (period: string) => api.get(`/analytics/pairs?period=${period}`),

  // Monitoring
  getSystemStatus: () => api.get('/admin/monitoring/status'),
  getMetrics: () => api.get('/admin/monitoring/metrics'),
  getAlerts: () => api.get('/admin/monitoring/alerts'),
};

export default api;
