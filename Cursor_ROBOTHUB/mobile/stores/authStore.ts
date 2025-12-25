/**
 * Auth Store - RobotTraderHub Mobile
 * Global authentication state management with Zustand
 */
import { create } from 'zustand';
import * as SecureStore from 'expo-secure-store';
import { api } from '../services/api';

interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  avatar?: string;
  role: 'user' | 'admin';
  isVerified: boolean;
  createdAt: string;
}

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;

  // Actions
  initialize: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, firstName: string, lastName: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshTokens: () => Promise<void>;
  updateUser: (user: Partial<User>) => void;
  clearError: () => void;
}

const ACCESS_TOKEN_KEY = 'robottraderhub_access_token';
const REFRESH_TOKEN_KEY = 'robottraderhub_refresh_token';
const USER_KEY = 'robottraderhub_user';

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  isAuthenticated: false,
  isLoading: true,
  error: null,

  initialize: async () => {
    try {
      const accessToken = await SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
      const refreshToken = await SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
      const userJson = await SecureStore.getItemAsync(USER_KEY);

      if (accessToken && refreshToken && userJson) {
        const user = JSON.parse(userJson);
        
        // Set the token for API calls
        api.setAuthToken(accessToken);
        
        // Verify token is still valid
        try {
          const response = await api.getMe();
          set({
            user: response.data,
            accessToken,
            refreshToken,
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (error) {
          // Token expired, try to refresh
          await get().refreshTokens();
        }
      } else {
        set({ isLoading: false });
      }
    } catch (error) {
      console.error('Failed to initialize auth:', error);
      set({ isLoading: false });
    }
  },

  login: async (email: string, password: string) => {
    set({ isLoading: true, error: null });
    
    try {
      const response = await api.login(email, password);
      const { access_token, refresh_token, user } = response.data;

      // Store tokens securely
      await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, access_token);
      await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, refresh_token);
      await SecureStore.setItemAsync(USER_KEY, JSON.stringify(user));

      // Set token for API
      api.setAuthToken(access_token);

      set({
        user,
        accessToken: access_token,
        refreshToken: refresh_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Login failed';
      set({ error: message, isLoading: false });
      throw new Error(message);
    }
  },

  register: async (email: string, password: string, firstName: string, lastName: string) => {
    set({ isLoading: true, error: null });
    
    try {
      const response = await api.register({
        email,
        password,
        first_name: firstName,
        last_name: lastName,
      });
      const { access_token, refresh_token, user } = response.data;

      // Store tokens securely
      await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, access_token);
      await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, refresh_token);
      await SecureStore.setItemAsync(USER_KEY, JSON.stringify(user));

      // Set token for API
      api.setAuthToken(access_token);

      set({
        user,
        accessToken: access_token,
        refreshToken: refresh_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Registration failed';
      set({ error: message, isLoading: false });
      throw new Error(message);
    }
  },

  logout: async () => {
    set({ isLoading: true });
    
    try {
      // Call logout endpoint
      await api.logout();
    } catch (error) {
      // Ignore errors, logout anyway
    }

    // Clear secure storage
    await SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY);
    await SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY);
    await SecureStore.deleteItemAsync(USER_KEY);

    // Clear API token
    api.setAuthToken(null);

    set({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: false,
    });
  },

  refreshTokens: async () => {
    const { refreshToken } = get();
    
    if (!refreshToken) {
      set({ isAuthenticated: false, isLoading: false });
      return;
    }

    try {
      const response = await api.refreshToken(refreshToken);
      const { access_token, refresh_token } = response.data;

      // Store new tokens
      await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, access_token);
      await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, refresh_token);

      // Set new token for API
      api.setAuthToken(access_token);

      // Get updated user info
      const userResponse = await api.getMe();

      set({
        user: userResponse.data,
        accessToken: access_token,
        refreshToken: refresh_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error) {
      // Refresh failed, logout
      await get().logout();
    }
  },

  updateUser: (userData: Partial<User>) => {
    const { user } = get();
    if (user) {
      const updatedUser = { ...user, ...userData };
      set({ user: updatedUser });
      SecureStore.setItemAsync(USER_KEY, JSON.stringify(updatedUser));
    }
  },

  clearError: () => {
    set({ error: null });
  },
}));

