/**
 * useRobotWebSocket Hook
 * Real-time WebSocket connection for robot trade updates
 * Provides live trade data, robot status, and notifications
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import { message } from 'antd';

// WebSocket message types
export type WebSocketMessageType = 
    | 'robot_status'
    | 'trade_opened'
    | 'trade_closed'
    | 'trade_modified'
    | 'balance_update'
    | 'alert'
    | 'heartbeat'
    | 'error';

// Robot status from WebSocket
export interface RobotStatus {
    status: 'running' | 'stopped' | 'error' | 'paused';
    lastHeartbeat: string;
    uptime: number;
    tradesToday: number;
    profitToday: number;
}

// Live trade data
export interface LiveTrade {
    id: string;
    symbol: string;
    type: 'BUY' | 'SELL';
    volume: number;
    openPrice: number;
    currentPrice: number;
    stopLoss: number;
    takeProfit: number;
    profit: number;
    pips: number;
    openTime: string;
    magicNumber: number;
}

// Account balance data
export interface AccountBalance {
    balance: number;
    equity: number;
    margin: number;
    freeMargin: number;
    marginLevel: number;
    currency: string;
}

// WebSocket message structure
export interface WebSocketMessage {
    type: WebSocketMessageType;
    timestamp: string;
    data: any;
}

interface UseRobotWebSocketOptions {
    autoConnect?: boolean;
    reconnectInterval?: number;
    maxReconnectAttempts?: number;
    onMessage?: (message: WebSocketMessage) => void;
    onConnect?: () => void;
    onDisconnect?: () => void;
    onError?: (error: Event) => void;
}

interface UseRobotWebSocketReturn {
    isConnected: boolean;
    isConnecting: boolean;
    robotStatus: RobotStatus | null;
    liveTrades: LiveTrade[];
    accountBalance: AccountBalance | null;
    lastUpdate: Date | null;
    connect: () => void;
    disconnect: () => void;
    sendMessage: (type: string, data: any) => void;
}

const DEFAULT_OPTIONS: UseRobotWebSocketOptions = {
    autoConnect: true,
    reconnectInterval: 5000,
    maxReconnectAttempts: 10,
};

export function useRobotWebSocket(
    options: UseRobotWebSocketOptions = {}
): UseRobotWebSocketReturn {
    const mergedOptions = { ...DEFAULT_OPTIONS, ...options };
    
    const [isConnected, setIsConnected] = useState(false);
    const [isConnecting, setIsConnecting] = useState(false);
    const [robotStatus, setRobotStatus] = useState<RobotStatus | null>(null);
    const [liveTrades, setLiveTrades] = useState<LiveTrade[]>([]);
    const [accountBalance, setAccountBalance] = useState<AccountBalance | null>(null);
    const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
    
    const wsRef = useRef<WebSocket | null>(null);
    const reconnectAttemptsRef = useRef(0);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const heartbeatIntervalRef = useRef<NodeJS.Timeout | null>(null);
    
    // Get WebSocket URL from environment
    const getWebSocketUrl = useCallback(() => {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = import.meta.env.VITE_WS_HOST || window.location.host;
        const path = '/ws/robot';
        
        // Get auth token
        const token = localStorage.getItem('accessToken');
        
        return `${protocol}//${host}${path}?token=${token}`;
    }, []);
    
    // Handle incoming messages
    const handleMessage = useCallback((event: MessageEvent) => {
        try {
            const message: WebSocketMessage = JSON.parse(event.data);
            setLastUpdate(new Date());
            
            switch (message.type) {
                case 'robot_status':
                    setRobotStatus(message.data);
                    break;
                    
                case 'trade_opened':
                    setLiveTrades(prev => [...prev, message.data]);
                    if (mergedOptions.onMessage) {
                        message.info(`Trade opened: ${message.data.type} ${message.data.symbol}`);
                    }
                    break;
                    
                case 'trade_closed':
                    setLiveTrades(prev => prev.filter(t => t.id !== message.data.id));
                    const profit = message.data.profit;
                    if (profit >= 0) {
                        message.success(`Trade closed: +$${profit.toFixed(2)}`);
                    } else {
                        message.warning(`Trade closed: -$${Math.abs(profit).toFixed(2)}`);
                    }
                    break;
                    
                case 'trade_modified':
                    setLiveTrades(prev => 
                        prev.map(t => t.id === message.data.id ? { ...t, ...message.data } : t)
                    );
                    break;
                    
                case 'balance_update':
                    setAccountBalance(message.data);
                    break;
                    
                case 'alert':
                    const alertLevel = message.data.level || 'info';
                    if (alertLevel === 'error') {
                        message.error(message.data.message);
                    } else if (alertLevel === 'warning') {
                        message.warning(message.data.message);
                    } else {
                        message.info(message.data.message);
                    }
                    break;
                    
                case 'heartbeat':
                    // Just update last update time
                    break;
                    
                case 'error':
                    console.error('WebSocket error:', message.data);
                    message.error(message.data.message || 'Connection error');
                    break;
                    
                default:
                    console.log('Unknown message type:', message.type);
            }
            
            // Call custom handler if provided
            if (mergedOptions.onMessage) {
                mergedOptions.onMessage(message);
            }
            
        } catch (error) {
            console.error('Failed to parse WebSocket message:', error);
        }
    }, [mergedOptions]);
    
    // Connect to WebSocket
    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            console.log('WebSocket already connected');
            return;
        }
        
        if (isConnecting) {
            console.log('WebSocket connection in progress');
            return;
        }
        
        setIsConnecting(true);
        
        try {
            const url = getWebSocketUrl();
            console.log('Connecting to WebSocket:', url);
            
            wsRef.current = new WebSocket(url);
            
            wsRef.current.onopen = () => {
                console.log('WebSocket connected');
                setIsConnected(true);
                setIsConnecting(false);
                reconnectAttemptsRef.current = 0;
                
                // Start heartbeat
                heartbeatIntervalRef.current = setInterval(() => {
                    if (wsRef.current?.readyState === WebSocket.OPEN) {
                        wsRef.current.send(JSON.stringify({ type: 'ping' }));
                    }
                }, 30000);
                
                if (mergedOptions.onConnect) {
                    mergedOptions.onConnect();
                }
            };
            
            wsRef.current.onclose = (event) => {
                console.log('WebSocket disconnected:', event.code, event.reason);
                setIsConnected(false);
                setIsConnecting(false);
                
                // Clear heartbeat
                if (heartbeatIntervalRef.current) {
                    clearInterval(heartbeatIntervalRef.current);
                }
                
                if (mergedOptions.onDisconnect) {
                    mergedOptions.onDisconnect();
                }
                
                // Attempt reconnection
                if (reconnectAttemptsRef.current < (mergedOptions.maxReconnectAttempts || 10)) {
                    reconnectAttemptsRef.current++;
                    console.log(`Reconnection attempt ${reconnectAttemptsRef.current}`);
                    
                    reconnectTimeoutRef.current = setTimeout(() => {
                        connect();
                    }, mergedOptions.reconnectInterval);
                }
            };
            
            wsRef.current.onerror = (error) => {
                console.error('WebSocket error:', error);
                setIsConnecting(false);
                
                if (mergedOptions.onError) {
                    mergedOptions.onError(error);
                }
            };
            
            wsRef.current.onmessage = handleMessage;
            
        } catch (error) {
            console.error('Failed to create WebSocket:', error);
            setIsConnecting(false);
        }
    }, [getWebSocketUrl, handleMessage, isConnecting, mergedOptions]);
    
    // Disconnect from WebSocket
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
        
        setIsConnected(false);
        setIsConnecting(false);
        reconnectAttemptsRef.current = 0;
    }, []);
    
    // Send message through WebSocket
    const sendMessage = useCallback((type: string, data: any) => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify({
                type,
                data,
                timestamp: new Date().toISOString()
            }));
        } else {
            console.warn('WebSocket not connected');
        }
    }, []);
    
    // Auto-connect on mount
    useEffect(() => {
        if (mergedOptions.autoConnect) {
            connect();
        }
        
        return () => {
            disconnect();
        };
    }, []);
    
    // Simulate live trade updates for development
    useEffect(() => {
        if (!isConnected && mergedOptions.autoConnect) {
            // Simulate live updates when not connected to real WebSocket
            const simulateInterval = setInterval(() => {
                // Simulate random price updates for demo
                setLiveTrades(prev => prev.map(trade => ({
                    ...trade,
                    currentPrice: trade.currentPrice + (Math.random() - 0.5) * 0.5,
                    profit: trade.profit + (Math.random() - 0.5) * 5,
                    pips: trade.pips + (Math.random() - 0.5) * 2
                })));
                setLastUpdate(new Date());
            }, 2000);
            
            return () => clearInterval(simulateInterval);
        }
    }, [isConnected, mergedOptions.autoConnect]);
    
    return {
        isConnected,
        isConnecting,
        robotStatus,
        liveTrades,
        accountBalance,
        lastUpdate,
        connect,
        disconnect,
        sendMessage
    };
}

export default useRobotWebSocket;

