/**
 * Test Utilities for React Components
 * Provides wrappers and helpers for testing
 */
import React, { ReactElement, ReactNode } from 'react';
import { render, RenderOptions, RenderResult } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { ConfigProvider } from 'antd';

// Import your actual reducers
import authReducer from '../store/authSlice';

// ============================================================================
// MOCK DATA
// ============================================================================

export const mockUser = {
  id: 'test-user-id',
  email: 'test@example.com',
  first_name: 'Test',
  last_name: 'User',
  status: 'active' as const,
  email_verified: true,
  two_factor_enabled: false,
  created_at: new Date().toISOString(),
};

export const mockSignalsCapabilities = {
  scopes: ['signals'],
  limits: { max_signals_per_day: 100 },
};

export const mockRobotCapabilities = {
  scopes: ['robot', 'signals'],
  limits: { max_robots: 3, max_signals_per_day: 500 },
};

export const mockVipCapabilities = {
  scopes: ['vip', 'robot', 'signals', 'terminal', 'community'],
  limits: { max_robots: -1, max_signals_per_day: -1 },
};

export const mockRobot = {
  id: 'test-robot-id',
  user_id: 'test-user-id',
  name: 'Test RSI Robot',
  version: '1.0.0',
  status: 'inactive' as const,
  execution_mode: 'cloud' as const,
  balance: 10000,
  equity: 10500,
  total_trades: 25,
  total_pnl: 500,
  win_rate: 68,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

export const mockTrade = {
  id: 'test-trade-id',
  user_id: 'test-user-id',
  robot_id: 'test-robot-id',
  symbol: 'EURUSD',
  direction: 'buy' as const,
  entry_price: 1.0850,
  exit_price: 1.0900,
  volume: 0.1,
  take_profit: 1.0950,
  stop_loss: 1.0800,
  pnl: 50,
  pnl_percentage: 0.46,
  status: 'closed' as const,
  trade_type: 'robot' as const,
  entry_time: new Date().toISOString(),
  exit_time: new Date().toISOString(),
  created_at: new Date().toISOString(),
};

export const mockSignal = {
  id: 'test-signal-id',
  symbol: 'EURUSD',
  signal_type: 'buy' as const,
  timeframe: '1H',
  entry_price: 1.0850,
  take_profit: 1.0950,
  stop_loss: 1.0800,
  confidence_level: 85,
  rsi_value: 32,
  created_at: new Date().toISOString(),
};

// ============================================================================
// STORE CONFIGURATION
// ============================================================================

interface TestStoreConfig {
  preloadedState?: {
    auth?: {
      user: typeof mockUser | null;
      isAuthenticated: boolean;
      loading: boolean;
      error: string | null;
    };
  };
}

export function createTestStore(config: TestStoreConfig = {}) {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
    preloadedState: config.preloadedState,
  });
}

// ============================================================================
// WRAPPER COMPONENTS
// ============================================================================

interface AllProvidersProps {
  children: ReactNode;
  storeConfig?: TestStoreConfig;
}

/**
 * Wrapper with all providers for testing
 */
export function AllProviders({ children, storeConfig }: AllProvidersProps) {
  const store = createTestStore(storeConfig);
  
  return (
    <Provider store={store}>
      <ConfigProvider>
        <BrowserRouter>
          {children}
        </BrowserRouter>
      </ConfigProvider>
    </Provider>
  );
}

/**
 * Router-only wrapper
 */
export function RouterWrapper({ children }: { children: ReactNode }) {
  return <BrowserRouter>{children}</BrowserRouter>;
}

// ============================================================================
// CUSTOM RENDER
// ============================================================================

interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  storeConfig?: TestStoreConfig;
  route?: string;
}

/**
 * Custom render with all providers
 */
export function renderWithProviders(
  ui: ReactElement,
  options: CustomRenderOptions = {}
): RenderResult {
  const { storeConfig, route = '/', ...renderOptions } = options;
  
  // Set initial route
  window.history.pushState({}, 'Test page', route);
  
  const Wrapper = ({ children }: { children: ReactNode }) => (
    <AllProviders storeConfig={storeConfig}>{children}</AllProviders>
  );
  
  return render(ui, { wrapper: Wrapper, ...renderOptions });
}

/**
 * Render with authenticated user
 */
export function renderAuthenticated(
  ui: ReactElement,
  options: Omit<CustomRenderOptions, 'storeConfig'> & {
    user?: typeof mockUser;
  } = {}
): RenderResult {
  const { user = mockUser, ...rest } = options;
  
  return renderWithProviders(ui, {
    ...rest,
    storeConfig: {
      preloadedState: {
        auth: {
          user,
          isAuthenticated: true,
          loading: false,
          error: null,
        },
      },
    },
  });
}

/**
 * Render with unauthenticated state
 */
export function renderUnauthenticated(
  ui: ReactElement,
  options: Omit<CustomRenderOptions, 'storeConfig'> = {}
): RenderResult {
  return renderWithProviders(ui, {
    ...options,
    storeConfig: {
      preloadedState: {
        auth: {
          user: null,
          isAuthenticated: false,
          loading: false,
          error: null,
        },
      },
    },
  });
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

/**
 * Wait for loading state to complete
 */
export async function waitForLoadingToFinish() {
  await new Promise(resolve => setTimeout(resolve, 0));
}

/**
 * Generate UUID for tests
 */
export function generateTestId(): string {
  return `test-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Create mock API response
 */
export function createMockResponse<T>(data: T, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
    text: () => Promise.resolve(JSON.stringify(data)),
  } as Response;
}

// ============================================================================
// RE-EXPORT TESTING LIBRARY
// ============================================================================

export * from '@testing-library/react';
export { default as userEvent } from '@testing-library/user-event';

