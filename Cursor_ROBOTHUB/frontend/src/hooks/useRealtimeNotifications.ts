import { useEffect, useRef, useState, useCallback } from 'react';
import { notification } from 'antd';

interface WebSocketMessage {
  type: string;
  [key: string]: any;
}

interface UseRealtimeNotificationsOptions {
  enabled?: boolean;
  onNotification?: (data: any) => void;
  onTradeUpdate?: (data: any) => void;
  onSignal?: (data: any) => void;
  onRobotStatus?: (data: any) => void;
}

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8020/ws';

export const useRealtimeNotifications = (options: UseRealtimeNotificationsOptions = {}) => {
  const {
    enabled = true,
    onNotification,
    onTradeUpdate,
    onSignal,
    onRobotStatus,
  } = options;

  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const heartbeatIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const getToken = (): string | null => {
    try {
      const authTokens = localStorage.getItem('auth_tokens');
      if (authTokens) {
        const parsed = JSON.parse(authTokens);
        return parsed.access_token;
      }
    } catch (e) {
      console.error('Failed to get auth token:', e);
    }
    return null;
  };

  const connect = useCallback(() => {
    const token = getToken();
    if (!token) {
      console.log('No token available for WebSocket connection');
      return;
    }

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return; // Already connected
    }

    try {
      const ws = new WebSocket(`${WS_URL}?token=${token}`);

      ws.onopen = () => {
        console.log('WebSocket connected');
        setConnected(true);
        setError(null);

        // Start heartbeat
        heartbeatIntervalRef.current = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'heartbeat' }));
          }
        }, 30000); // Every 30 seconds

        // Subscribe to channels
        ws.send(JSON.stringify({ type: 'subscribe', channel: 'signals' }));
      };

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data);
          handleMessage(message);
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e);
        }
      };

      ws.onerror = (event) => {
        console.error('WebSocket error:', event);
        setError('WebSocket connection error');
      };

      ws.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason);
        setConnected(false);

        // Clear heartbeat
        if (heartbeatIntervalRef.current) {
          clearInterval(heartbeatIntervalRef.current);
        }

        // Attempt reconnect after delay (unless intentional close)
        if (event.code !== 1000 && enabled) {
          reconnectTimeoutRef.current = setTimeout(() => {
            console.log('Attempting WebSocket reconnection...');
            connect();
          }, 5000); // Reconnect after 5 seconds
        }
      };

      wsRef.current = ws;
    } catch (e) {
      console.error('Failed to create WebSocket:', e);
      setError('Failed to establish connection');
    }
  }, [enabled]);

  const handleMessage = (message: WebSocketMessage) => {
    switch (message.type) {
      case 'connected':
        console.log('WebSocket: Connected to server');
        break;

      case 'pong':
      case 'heartbeat_ack':
        // Heartbeat response, connection is alive
        break;

      case 'notification':
        // Show notification toast
        notification.info({
          message: message.title || 'Notification',
          description: message.message,
          placement: 'topRight',
        });
        onNotification?.(message);
        break;

      case 'trade_update':
        // Trade executed/updated
        notification.success({
          message: 'Trade Update',
          description: `${message.action} ${message.symbol}: ${message.volume} lots`,
          placement: 'topRight',
        });
        onTradeUpdate?.(message);
        break;

      case 'new_signal':
        // New trading signal
        notification.info({
          message: `📈 New Signal: ${message.symbol}`,
          description: `${message.direction} @ ${message.entry_price}`,
          placement: 'topRight',
          duration: 10,
        });
        onSignal?.(message);
        break;

      case 'robot_status':
        // Robot status change
        const statusColor = message.status === 'running' ? 'success' : 
                           message.status === 'error' ? 'error' : 'info';
        notification[statusColor]({
          message: `Robot: ${message.robot_name}`,
          description: `Status: ${message.status}`,
          placement: 'topRight',
        });
        onRobotStatus?.(message);
        break;

      case 'broadcast':
        // System-wide broadcast
        notification.warning({
          message: message.title || 'System Notice',
          description: message.message,
          placement: 'top',
          duration: 15,
        });
        break;

      case 'subscribed':
        console.log(`Subscribed to channel: ${message.channel}`);
        break;

      default:
        console.log('Unknown WebSocket message type:', message.type);
    }
  };

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close(1000, 'User disconnect');
      wsRef.current = null;
    }
    setConnected(false);
  }, []);

  const send = useCallback((message: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket not connected, cannot send message');
    }
  }, []);

  const subscribe = useCallback((channel: string) => {
    send({ type: 'subscribe', channel });
  }, [send]);

  const unsubscribe = useCallback((channel: string) => {
    send({ type: 'unsubscribe', channel });
  }, [send]);

  useEffect(() => {
    if (enabled) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [enabled, connect, disconnect]);

  return {
    connected,
    error,
    connect,
    disconnect,
    send,
    subscribe,
    unsubscribe,
  };
};

export default useRealtimeNotifications;

