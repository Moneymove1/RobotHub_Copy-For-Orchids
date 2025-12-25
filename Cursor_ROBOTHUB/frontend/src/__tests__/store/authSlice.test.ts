import { describe, it, expect, beforeEach } from 'vitest';
import authReducer, {
  setCredentials,
  logout,
  setLoading,
  setError,
  clearError,
} from '@/store/authSlice';

interface AuthState {
  user: any | null;
  token: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  loading: boolean;
  error: string | null;
}

const initialState: AuthState = {
  user: null,
  token: null,
  refreshToken: null,
  isAuthenticated: false,
  loading: false,
  error: null,
};

describe('authSlice', () => {
  it('returns initial state', () => {
    const result = authReducer(undefined, { type: 'unknown' });
    expect(result).toEqual(initialState);
  });

  describe('setCredentials', () => {
    it('sets user and token', () => {
      const payload = {
        user: { id: '123', email: 'test@example.com', role: 'user' },
        token: 'access-token',
        refreshToken: 'refresh-token',
      };

      const result = authReducer(initialState, setCredentials(payload));

      expect(result.user).toEqual(payload.user);
      expect(result.token).toBe(payload.token);
      expect(result.refreshToken).toBe(payload.refreshToken);
      expect(result.isAuthenticated).toBe(true);
    });

    it('clears any existing error', () => {
      const stateWithError = { ...initialState, error: 'Some error' };
      const payload = {
        user: { id: '123', email: 'test@example.com' },
        token: 'access-token',
      };

      const result = authReducer(stateWithError, setCredentials(payload));

      expect(result.error).toBeNull();
    });
  });

  describe('logout', () => {
    it('clears user and token', () => {
      const authenticatedState = {
        ...initialState,
        user: { id: '123', email: 'test@example.com' },
        token: 'access-token',
        refreshToken: 'refresh-token',
        isAuthenticated: true,
      };

      const result = authReducer(authenticatedState, logout());

      expect(result.user).toBeNull();
      expect(result.token).toBeNull();
      expect(result.refreshToken).toBeNull();
      expect(result.isAuthenticated).toBe(false);
    });
  });

  describe('setLoading', () => {
    it('sets loading state to true', () => {
      const result = authReducer(initialState, setLoading(true));
      expect(result.loading).toBe(true);
    });

    it('sets loading state to false', () => {
      const loadingState = { ...initialState, loading: true };
      const result = authReducer(loadingState, setLoading(false));
      expect(result.loading).toBe(false);
    });
  });

  describe('setError', () => {
    it('sets error message', () => {
      const errorMessage = 'Invalid credentials';
      const result = authReducer(initialState, setError(errorMessage));

      expect(result.error).toBe(errorMessage);
      expect(result.loading).toBe(false);
    });
  });

  describe('clearError', () => {
    it('clears error message', () => {
      const stateWithError = { ...initialState, error: 'Some error' };
      const result = authReducer(stateWithError, clearError());

      expect(result.error).toBeNull();
    });
  });
});

