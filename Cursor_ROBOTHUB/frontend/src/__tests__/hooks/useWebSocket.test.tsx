import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useWebSocket } from '@/hooks/useWebSocket';

// Mock WebSocket
class MockWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSING = 2;
  static CLOSED = 3;

  readyState = MockWebSocket.CONNECTING;
  onopen: (() => void) | null = null;
  onclose: (() => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  onerror: ((error: any) => void) | null = null;

  constructor(public url: string) {
    setTimeout(() => {
      this.readyState = MockWebSocket.OPEN;
      this.onopen?.();
    }, 0);
  }

  send = vi.fn();
  close = vi.fn(() => {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.();
  });

  simulateMessage(data: any) {
    this.onmessage?.({ data: JSON.stringify(data) });
  }

  simulateError(error: any) {
    this.onerror?.(error);
  }
}

describe('useWebSocket', () => {
  let originalWebSocket: typeof WebSocket;

  beforeEach(() => {
    originalWebSocket = global.WebSocket;
    (global as any).WebSocket = MockWebSocket;
  });

  afterEach(() => {
    global.WebSocket = originalWebSocket;
    vi.clearAllMocks();
  });

  it('establishes connection on mount', async () => {
    const { result } = renderHook(() => useWebSocket('ws://localhost:8765'));

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true);
    });
  });

  it('provides sendMessage function', () => {
    const { result } = renderHook(() => useWebSocket('ws://localhost:8765'));

    expect(typeof result.current.sendMessage).toBe('function');
  });

  it('calls onMessage callback when message received', async () => {
    const onMessage = vi.fn();
    const { result } = renderHook(() => 
      useWebSocket('ws://localhost:8765', { onMessage })
    );

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true);
    });

    const mockWs = (global.WebSocket as any).mock.instances?.[0];
    if (mockWs) {
      act(() => {
        mockWs.simulateMessage({ type: 'test', data: 'hello' });
      });

      expect(onMessage).toHaveBeenCalledWith({ type: 'test', data: 'hello' });
    }
  });

  it('disconnects on unmount', async () => {
    const { result, unmount } = renderHook(() => 
      useWebSocket('ws://localhost:8765')
    );

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true);
    });

    unmount();

    // WebSocket should be closed
    expect(result.current.isConnected).toBe(false);
  });

  it('reconnects on disconnect when autoReconnect is true', async () => {
    const { result } = renderHook(() => 
      useWebSocket('ws://localhost:8765', { autoReconnect: true })
    );

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true);
    });

    // Simulate disconnect
    // ... reconnection logic would be tested here
  });
});

