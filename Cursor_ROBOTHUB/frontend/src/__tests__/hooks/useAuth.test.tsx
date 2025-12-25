import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { useAuth } from '@/hooks/useAuth';
import authReducer from '@/store/authSlice';

// Create a mock store
const createMockStore = (initialState = {}) => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: {
      auth: {
        user: null,
        token: null,
        isAuthenticated: false,
        loading: false,
        error: null,
        ...initialState,
      },
    },
  });
};

// Wrapper component
const wrapper = ({ children, store }: { children: React.ReactNode; store: any }) => (
  <Provider store={store}>{children}</Provider>
);

describe('useAuth', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it('returns initial unauthenticated state', () => {
    const store = createMockStore();
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => wrapper({ children, store }),
    });

    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
    expect(result.current.loading).toBe(false);
  });

  it('returns authenticated state when user is logged in', () => {
    const mockUser = {
      id: '123',
      email: 'test@example.com',
      role: 'user',
    };
    
    const store = createMockStore({
      user: mockUser,
      token: 'test-token',
      isAuthenticated: true,
    });

    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => wrapper({ children, store }),
    });

    expect(result.current.isAuthenticated).toBe(true);
    expect(result.current.user).toEqual(mockUser);
  });

  it('provides login function', () => {
    const store = createMockStore();
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => wrapper({ children, store }),
    });

    expect(typeof result.current.login).toBe('function');
  });

  it('provides logout function', () => {
    const store = createMockStore();
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => wrapper({ children, store }),
    });

    expect(typeof result.current.logout).toBe('function');
  });

  it('returns isAdmin correctly for admin users', () => {
    const mockAdminUser = {
      id: '123',
      email: 'admin@example.com',
      role: 'admin',
    };
    
    const store = createMockStore({
      user: mockAdminUser,
      token: 'test-token',
      isAuthenticated: true,
    });

    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => wrapper({ children, store }),
    });

    expect(result.current.isAdmin).toBe(true);
  });

  it('returns isAdmin false for regular users', () => {
    const mockUser = {
      id: '123',
      email: 'user@example.com',
      role: 'user',
    };
    
    const store = createMockStore({
      user: mockUser,
      token: 'test-token',
      isAuthenticated: true,
    });

    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => wrapper({ children, store }),
    });

    expect(result.current.isAdmin).toBe(false);
  });
});

