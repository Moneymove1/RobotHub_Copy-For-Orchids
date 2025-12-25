/**
 * Vitest Setup File
 * Configures testing environment and global utilities
 */
import '@testing-library/jest-dom';
import { vi } from 'vitest';

// ============================================================================
// MOCK BROWSER APIS
// ============================================================================

// Mock localStorage
const localStorageMock = {
  store: {} as Record<string, string>,
  getItem: vi.fn((key: string) => localStorageMock.store[key] || null),
  setItem: vi.fn((key: string, value: string) => {
    localStorageMock.store[key] = value;
  }),
  removeItem: vi.fn((key: string) => {
    delete localStorageMock.store[key];
  }),
  clear: vi.fn(() => {
    localStorageMock.store = {};
  }),
};
Object.defineProperty(window, 'localStorage', { value: localStorageMock });

// Mock sessionStorage
const sessionStorageMock = {
  store: {} as Record<string, string>,
  getItem: vi.fn((key: string) => sessionStorageMock.store[key] || null),
  setItem: vi.fn((key: string, value: string) => {
    sessionStorageMock.store[key] = value;
  }),
  removeItem: vi.fn((key: string) => {
    delete sessionStorageMock.store[key];
  }),
  clear: vi.fn(() => {
    sessionStorageMock.store = {};
  }),
};
Object.defineProperty(window, 'sessionStorage', { value: sessionStorageMock });

// Mock matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock IntersectionObserver
const intersectionObserverMock = vi.fn(() => ({
  disconnect: vi.fn(),
  observe: vi.fn(),
  unobserve: vi.fn(),
  takeRecords: vi.fn(),
}));
Object.defineProperty(window, 'IntersectionObserver', {
  writable: true,
  value: intersectionObserverMock,
});

// Mock ResizeObserver
const resizeObserverMock = vi.fn(() => ({
  disconnect: vi.fn(),
  observe: vi.fn(),
  unobserve: vi.fn(),
}));
Object.defineProperty(window, 'ResizeObserver', {
  writable: true,
  value: resizeObserverMock,
});

// Mock scrollTo
Object.defineProperty(window, 'scrollTo', {
  writable: true,
  value: vi.fn(),
});

// Mock fetch
global.fetch = vi.fn();

// ============================================================================
// RESET MOCKS BETWEEN TESTS
// ============================================================================

beforeEach(() => {
  // Clear localStorage mock
  localStorageMock.store = {};
  localStorageMock.getItem.mockClear();
  localStorageMock.setItem.mockClear();
  localStorageMock.removeItem.mockClear();
  localStorageMock.clear.mockClear();
  
  // Clear sessionStorage mock
  sessionStorageMock.store = {};
  sessionStorageMock.getItem.mockClear();
  sessionStorageMock.setItem.mockClear();
  sessionStorageMock.removeItem.mockClear();
  sessionStorageMock.clear.mockClear();
  
  // Clear fetch mock
  vi.mocked(global.fetch).mockClear();
});

// ============================================================================
// SUPPRESS CONSOLE ERRORS IN TESTS (optional)
// ============================================================================

const originalError = console.error;
beforeAll(() => {
  console.error = (...args: unknown[]) => {
    // Suppress React act() warnings and other noisy logs
    const suppressPatterns = [
      'Warning: ReactDOM.render',
      'Warning: An update to',
      'act()',
    ];
    const message = args[0]?.toString() || '';
    if (suppressPatterns.some(pattern => message.includes(pattern))) {
      return;
    }
    originalError.call(console, ...args);
  };
});

afterAll(() => {
  console.error = originalError;
});

// ============================================================================
// GLOBAL TEST UTILITIES
// ============================================================================

declare global {
  // eslint-disable-next-line no-var
  var testUtils: {
    waitForAsync: (ms: number) => Promise<void>;
    mockApiResponse: (data: unknown, status?: number) => void;
    mockApiError: (message: string, status?: number) => void;
  };
}

global.testUtils = {
  /**
   * Wait for async operations in tests
   */
  waitForAsync: (ms: number) => new Promise(resolve => setTimeout(resolve, ms)),
  
  /**
   * Mock successful API response
   */
  mockApiResponse: (data: unknown, status = 200) => {
    vi.mocked(global.fetch).mockResolvedValueOnce({
      ok: status >= 200 && status < 300,
      status,
      json: () => Promise.resolve(data),
      text: () => Promise.resolve(JSON.stringify(data)),
    } as Response);
  },
  
  /**
   * Mock API error response
   */
  mockApiError: (message: string, status = 400) => {
    vi.mocked(global.fetch).mockResolvedValueOnce({
      ok: false,
      status,
      json: () => Promise.resolve({ error: message, detail: message }),
      text: () => Promise.resolve(JSON.stringify({ error: message })),
    } as Response);
  },
};

export {};

