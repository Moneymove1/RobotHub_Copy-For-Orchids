/**
 * API Service - RobotTraderHub Mobile
 * Handles all HTTP requests to the backend
 */
import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios';
import Constants from 'expo-constants';

const API_BASE_URL = Constants.expoConfig?.extra?.apiUrl || 'https://api.robottraderhub.com';

class ApiService {
  private client: AxiosInstance;
  private authToken: string | null = null;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor
    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        if (this.authToken && config.headers) {
          config.headers.Authorization = `Bearer ${this.authToken}`;
        }
        return config;
      },
      (error: AxiosError) => Promise.reject(error)
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        // Handle 401 errors - token expired
        if (error.response?.status === 401) {
          // Let the auth store handle token refresh
          // This will be caught by the calling code
        }
        return Promise.reject(error);
      }
    );
  }

  setAuthToken(token: string | null) {
    this.authToken = token;
  }

  // ============ Auth Endpoints ============
  async login(email: string, password: string) {
    return this.client.post('/api/auth/login', { email, password });
  }

  async register(data: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
  }) {
    return this.client.post('/api/auth/register', data);
  }

  async logout() {
    return this.client.post('/api/auth/logout');
  }

  async refreshToken(refreshToken: string) {
    return this.client.post('/api/auth/refresh', { refresh_token: refreshToken });
  }

  async forgotPassword(email: string) {
    return this.client.post('/api/auth/forgot-password', { email });
  }

  async resetPassword(token: string, password: string) {
    return this.client.post('/api/auth/reset-password', { token, password });
  }

  // ============ User Endpoints ============
  async getMe() {
    return this.client.get('/api/me');
  }

  async updateProfile(data: any) {
    return this.client.put('/api/me', data);
  }

  async updateAvatar(formData: FormData) {
    return this.client.post('/api/me/avatar', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  }

  async getNotifications() {
    return this.client.get('/api/me/notifications');
  }

  async markNotificationRead(id: string) {
    return this.client.put(`/api/me/notifications/${id}/read`);
  }

  // ============ Dashboard Endpoints ============
  async getDashboard() {
    return this.client.get('/api/dashboard');
  }

  async getDashboardStats() {
    return this.client.get('/api/dashboard/stats');
  }

  // ============ Trading Account Endpoints ============
  async getTradingAccounts() {
    return this.client.get('/api/trading/accounts');
  }

  async connectTradingAccount(data: {
    broker: string;
    server: string;
    login: string;
    password: string;
    platform: 'mt5' | 'mt4';
  }) {
    return this.client.post('/api/trading/accounts/connect', data);
  }

  async testTradingConnection(data: {
    broker: string;
    server: string;
    login: string;
    password: string;
    platform: 'mt5' | 'mt4';
  }) {
    return this.client.post('/api/trading/accounts/test', data);
  }

  async disconnectTradingAccount(accountId: string) {
    return this.client.delete(`/api/trading/accounts/${accountId}`);
  }

  async setDefaultAccount(accountId: string) {
    return this.client.put(`/api/trading/accounts/${accountId}/default`);
  }

  // ============ Robot Endpoints ============
  async getRobotStatus() {
    return this.client.get('/api/robot/status');
  }

  async getRobotConfig() {
    return this.client.get('/api/robot/config');
  }

  async updateRobotConfig(config: any) {
    return this.client.put('/api/robot/config', config);
  }

  async startRobot() {
    return this.client.post('/api/robot/start');
  }

  async stopRobot() {
    return this.client.post('/api/robot/stop');
  }

  async getRobotLogs(params?: { limit?: number; offset?: number }) {
    return this.client.get('/api/robot/logs', { params });
  }

  // ============ Trade Endpoints ============
  async getTrades(params?: {
    status?: 'open' | 'closed';
    limit?: number;
    offset?: number;
  }) {
    return this.client.get('/api/trades', { params });
  }

  async getTradeById(id: string) {
    return this.client.get(`/api/trades/${id}`);
  }

  async closeTrade(id: string) {
    return this.client.post(`/api/trades/${id}/close`);
  }

  async modifyTrade(id: string, data: { sl?: number; tp?: number }) {
    return this.client.put(`/api/trades/${id}`, data);
  }

  // ============ Signal Endpoints ============
  async getSignals(params?: { limit?: number; offset?: number }) {
    return this.client.get('/api/signals', { params });
  }

  async getSignalById(id: string) {
    return this.client.get(`/api/signals/${id}`);
  }

  // ============ Wallet Endpoints ============
  async getWalletBalance() {
    return this.client.get('/api/wallet/balance');
  }

  async getTransactions(params?: { limit?: number; offset?: number }) {
    return this.client.get('/api/wallet/transactions', { params });
  }

  async deposit(data: { amount: number; method: string }) {
    return this.client.post('/api/wallet/deposit', data);
  }

  async withdraw(data: { amount: number; method: string; address?: string }) {
    return this.client.post('/api/wallet/withdraw', data);
  }

  // ============ Subscription Endpoints ============
  async getSubscription() {
    return this.client.get('/api/subscription');
  }

  async getPlans() {
    return this.client.get('/api/subscription/plans');
  }

  async subscribe(planId: string) {
    return this.client.post('/api/subscription/subscribe', { plan_id: planId });
  }

  async cancelSubscription() {
    return this.client.post('/api/subscription/cancel');
  }

  // ============ Analytics Endpoints ============
  async getAnalytics(params?: { period?: string }) {
    return this.client.get('/api/analytics', { params });
  }

  async getPerformanceChart(params?: { period?: string; interval?: string }) {
    return this.client.get('/api/analytics/performance', { params });
  }

  // ============ Support Endpoints ============
  async getTickets() {
    return this.client.get('/api/support/tickets');
  }

  async createTicket(data: { subject: string; message: string; priority?: string }) {
    return this.client.post('/api/support/tickets', data);
  }

  async getTicketMessages(ticketId: string) {
    return this.client.get(`/api/support/tickets/${ticketId}/messages`);
  }

  async sendTicketMessage(ticketId: string, message: string) {
    return this.client.post(`/api/support/tickets/${ticketId}/messages`, { message });
  }

  // ============ 2FA Endpoints ============
  async enable2FA() {
    return this.client.post('/api/auth/2fa/generate');
  }

  async verify2FA(code: string) {
    return this.client.post('/api/auth/2fa/enable', { otp_code: code });
  }

  async disable2FA(code: string) {
    return this.client.post('/api/auth/2fa/disable', { otp_code: code });
  }
}

export const api = new ApiService();

