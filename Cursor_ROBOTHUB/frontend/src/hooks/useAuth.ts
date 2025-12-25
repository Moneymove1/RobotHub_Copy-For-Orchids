/**
 * Authentication Hook
 * Manages user authentication state
 */
import { useState, useEffect, useCallback, createContext, useContext } from 'react';
import { apiService } from '../services/api';

export interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: string;
  status: string;
  emailVerified: boolean;
  kycVerified: boolean;
  is2FAEnabled: boolean;
  referralCode: string;
  avatar?: string;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
  expiresIn: number;
}

interface AuthState {
  user: User | null;
  tokens: AuthTokens | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

export interface LoginResult {
  success: boolean;
  requires2FA?: boolean;
  tempToken?: string;
}

interface AuthContextValue extends AuthState {
  login: (email: string, password: string, totp?: string) => Promise<LoginResult>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => void;
  updateUser: (updates: Partial<User>) => void;
  refreshAuth: () => Promise<void>;
}

interface RegisterData {
  email: string;
  password: string;
  firstName: string;
  lastName: string;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const useAuth = (): AuthContextValue => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const useAuthProvider = (): AuthContextValue => {
  const [state, setState] = useState<AuthState>({
    user: null,
    tokens: null,
    isAuthenticated: false,
    isLoading: true,
  });

  // Initialize from localStorage
  useEffect(() => {
    const initAuth = async () => {
      const storedTokens = localStorage.getItem('authTokens');
      if (storedTokens) {
        try {
          const tokens: AuthTokens = JSON.parse(storedTokens);
          // Fetch current user
          const response = await apiService.get('/user/me');
          setState({
            user: response.data,
            tokens,
            isAuthenticated: true,
            isLoading: false,
          });
        } catch {
          // Token invalid, clear storage
          localStorage.removeItem('authTokens');
          setState({ user: null, tokens: null, isAuthenticated: false, isLoading: false });
        }
      } else {
        setState(prev => ({ ...prev, isLoading: false }));
      }
    };

    initAuth();
  }, []);

  const login = useCallback(async (email: string, password: string, totp?: string): Promise<LoginResult> => {
    // Demo Login Bypass for all demo accounts
    const isDemoAccount = email.endsWith('@robottraderhub.com') &&
      (password === 'password123' || password === 'admin123' || password === 'demo123');

    if (isDemoAccount) {
      const isAdmin = email.startsWith('admin');
      const isVip = email.startsWith('vip');
      const isSignals = email.startsWith('signals');

      const mockUser: User = {
        id: isAdmin ? 'admin-1' : isVip ? 'vip-1' : isSignals ? 'signals-1' : 'user-1',
        email,
        firstName: isAdmin ? 'Admin' : isVip ? 'VIP' : isSignals ? 'Signals' : 'Demo',
        lastName: 'User',
        role: isAdmin ? 'admin' : 'member',
        status: 'active',
        emailVerified: true,
        kycVerified: true,
        is2FAEnabled: false,
        referralCode: 'DEMO123',
        avatar: undefined
      };
      const mockTokens: AuthTokens = {
        accessToken: 'mock-access-token',
        refreshToken: 'mock-refresh-token',
        tokenType: 'Bearer',
        expiresIn: 3600
      };

      // IMPORTANT: Save user AND tokens to localStorage
      localStorage.setItem('authTokens', JSON.stringify(mockTokens));
      localStorage.setItem('user', JSON.stringify(mockUser));

      setState({
        user: mockUser,
        tokens: mockTokens,
        isAuthenticated: true,
        isLoading: false,
      });
      return { success: true };
    }

    const response = await apiService.post('/auth/login', {
      email,
      password,
      totp_code: totp,
    });

    // Check if 2FA is required
    if (response.data.requires_2fa) {
      return {
        success: false,
        requires2FA: true,
        tempToken: response.data.temp_token,
      };
    }

    const tokens: AuthTokens = response.data;
    localStorage.setItem('authTokens', JSON.stringify(tokens));

    // Fetch user profile
    const userResponse = await apiService.get('/user/me');

    setState({
      user: userResponse.data,
      tokens,
      isAuthenticated: true,
      isLoading: false,
    });

    return { success: true };
  }, []);

  const register = useCallback(async (data: RegisterData) => {
    const response = await apiService.post('/auth/register', data);

    const tokens: AuthTokens = response.data;
    localStorage.setItem('authTokens', JSON.stringify(tokens));

    // Fetch user profile
    const userResponse = await apiService.get('/user/me');

    setState({
      user: userResponse.data,
      tokens,
      isAuthenticated: true,
      isLoading: false,
    });
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('authTokens');
    localStorage.removeItem('user');
    setState({
      user: null,
      tokens: null,
      isAuthenticated: false,
      isLoading: false,
    });
  }, []);

  const updateUser = useCallback((updates: Partial<User>) => {
    setState(prev => ({
      ...prev,
      user: prev.user ? { ...prev.user, ...updates } : null,
    }));
  }, []);

  const refreshAuth = useCallback(async () => {
    if (!state.tokens?.refreshToken) return;

    try {
      const response = await apiService.post('/auth/refresh-token', {
        refreshToken: state.tokens.refreshToken,
      });

      const tokens: AuthTokens = response.data;
      localStorage.setItem('authTokens', JSON.stringify(tokens));

      setState(prev => ({ ...prev, tokens }));
    } catch {
      logout();
    }
  }, [state.tokens, logout]);

  return {
    ...state,
    login,
    register,
    logout,
    updateUser,
    refreshAuth,
  };
};

export { AuthContext };
export default useAuth;
