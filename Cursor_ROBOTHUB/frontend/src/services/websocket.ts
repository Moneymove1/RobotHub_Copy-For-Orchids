/**
 * WebSocket Service
 */
import { io, Socket } from 'socket.io-client';
import { showNotification } from '../components/common/NotificationToast';

class WebSocketService {
  private socket: Socket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;

  connect(token?: string) {
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:3000';
    const accessToken = token || localStorage.getItem('access_token');

    if (this.socket?.connected) {
      return;
    }

    this.socket = io(wsUrl, {
      auth: {
        token: accessToken,
      },
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionAttempts: this.maxReconnectAttempts,
      reconnectionDelay: 1000,
    });

    this.setupEventHandlers();
  }

  private setupEventHandlers() {
    if (!this.socket) return;

    this.socket.on('connect', () => {
      console.log('WebSocket connected');
      this.reconnectAttempts = 0;
    });

    this.socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason);
      if (reason === 'io server disconnect') {
        // Server disconnected, reconnect manually
        this.socket?.connect();
      }
    });

    this.socket.on('connect_error', (error) => {
      console.error('WebSocket connection error:', error);
      this.reconnectAttempts++;
      if (this.reconnectAttempts >= this.maxReconnectAttempts) {
        showNotification('error', 'WebSocket connection failed', 'Please refresh the page');
      }
    });

    // Trading events
    this.socket.on('trade_update', (data: any) => {
      console.log('Trade update:', data);
      // Handle trade update
    });

    this.socket.on('robot_update', (data: any) => {
      console.log('Robot update:', data);
      // Handle robot update
    });

    this.socket.on('signal_new', (data: any) => {
      console.log('New signal:', data);
      showNotification('info', 'New Trading Signal', `${data.symbol} - ${data.signal_type}`);
    });

    this.socket.on('error', (error: any) => {
      console.error('WebSocket error:', error);
      showNotification('error', 'WebSocket Error', error.message);
    });
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
  }

  emit(event: string, data: any) {
    if (this.socket?.connected) {
      this.socket.emit(event, data);
    } else {
      console.warn('WebSocket not connected, cannot emit:', event);
    }
  }

  on(event: string, callback: (data: any) => void) {
    if (this.socket) {
      this.socket.on(event, callback);
    }
  }

  off(event: string, callback?: (data: any) => void) {
    if (this.socket) {
      this.socket.off(event, callback);
    }
  }

  get connected(): boolean {
    return this.socket?.connected || false;
  }
}

export const websocketService = new WebSocketService();
export default websocketService;

