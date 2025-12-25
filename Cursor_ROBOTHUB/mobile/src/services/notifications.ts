/**
 * Push Notification Service for React Native
 * Handles FCM registration, permission management, and notification handling
 */
import { Platform, Alert } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { apiService } from './api';

// Types
export interface NotificationData {
  type: string;
  timestamp: string;
  user_id: string;
  symbol?: string;
  direction?: string;
  entry?: string;
  sl?: string;
  tp?: string;
  confidence?: string;
  profit?: string;
  robot_id?: string;
  status?: string;
  action?: string;
  [key: string]: string | undefined;
}

export interface LocalNotification {
  id: string;
  title: string;
  body: string;
  data: NotificationData;
  timestamp: Date;
  read: boolean;
}

// FCM token storage key
const FCM_TOKEN_KEY = '@robothub_fcm_token';
const NOTIFICATIONS_KEY = '@robothub_notifications';

// Notification types enum
export enum NotificationType {
  SIGNAL_NEW = 'SIGNAL_NEW',
  TRADE_OPENED = 'TRADE_OPENED',
  TRADE_CLOSED = 'TRADE_CLOSED',
  DRAWDOWN_ALERT = 'DRAWDOWN_ALERT',
  ROBOT_STARTED = 'ROBOT_STARTED',
  ROBOT_STOPPED = 'ROBOT_STOPPED',
  ROBOT_ERROR = 'ROBOT_ERROR',
  PAYMENT_SUCCESS = 'PAYMENT_SUCCESS',
  SUBSCRIPTION_EXPIRING = 'SUBSCRIPTION_EXPIRING',
  SYSTEM_ALERT = 'SYSTEM_ALERT',
  COPY_TRADE = 'COPY_TRADE',
}

class NotificationService {
  private fcmToken: string | null = null;
  private isInitialized: boolean = false;
  private notificationListeners: ((notification: LocalNotification) => void)[] = [];

  /**
   * Initialize the notification service
   * Call this early in app startup
   */
  async initialize(): Promise<void> {
    if (this.isInitialized) return;

    try {
      // Check if we have a stored token
      const storedToken = await AsyncStorage.getItem(FCM_TOKEN_KEY);
      if (storedToken) {
        this.fcmToken = storedToken;
      }

      // Request permissions (will be handled by expo-notifications or react-native-firebase)
      await this.requestPermissions();

      // Get FCM token
      await this.getFCMToken();

      this.isInitialized = true;
      console.log('[Notifications] Service initialized');
    } catch (error) {
      console.error('[Notifications] Initialization failed:', error);
    }
  }

  /**
   * Request notification permissions
   */
  async requestPermissions(): Promise<boolean> {
    try {
      // This would use expo-notifications or @react-native-firebase/messaging
      // For now, we'll simulate permission request
      
      if (Platform.OS === 'ios') {
        // iOS requires explicit permission request
        // With @react-native-firebase/messaging:
        // const authStatus = await messaging().requestPermission();
        // return authStatus === messaging.AuthorizationStatus.AUTHORIZED ||
        //        authStatus === messaging.AuthorizationStatus.PROVISIONAL;
        console.log('[Notifications] iOS permission requested');
      }

      // Android 13+ requires POST_NOTIFICATIONS permission
      if (Platform.OS === 'android' && Platform.Version >= 33) {
        // PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.POST_NOTIFICATIONS);
        console.log('[Notifications] Android permission requested');
      }

      return true;
    } catch (error) {
      console.error('[Notifications] Permission request failed:', error);
      return false;
    }
  }

  /**
   * Get FCM token and register with backend
   */
  async getFCMToken(): Promise<string | null> {
    try {
      // With @react-native-firebase/messaging:
      // const token = await messaging().getToken();
      
      // Simulate token for development
      const token = this.fcmToken || `simulated-fcm-token-${Date.now()}`;
      
      if (token && token !== this.fcmToken) {
        this.fcmToken = token;
        await AsyncStorage.setItem(FCM_TOKEN_KEY, token);
        
        // Register with backend
        await this.registerTokenWithBackend(token);
      }

      return this.fcmToken;
    } catch (error) {
      console.error('[Notifications] Failed to get FCM token:', error);
      return null;
    }
  }

  /**
   * Register FCM token with backend
   */
  async registerTokenWithBackend(token: string): Promise<void> {
    try {
      await apiService.post('/push/register', {
        token,
        platform: Platform.OS,
        device_name: `${Platform.OS} Device`,
        device_id: null, // Would use device-info library
      });

      console.log('[Notifications] Token registered with backend');
    } catch (error) {
      console.error('[Notifications] Failed to register token:', error);
    }
  }

  /**
   * Handle incoming foreground notification
   */
  handleForegroundNotification(remoteMessage: {
    notification?: { title?: string; body?: string };
    data?: NotificationData;
  }): void {
    console.log('[Notifications] Foreground message:', remoteMessage);

    const notification: LocalNotification = {
      id: `notif-${Date.now()}`,
      title: remoteMessage.notification?.title || 'RobotTraderHub',
      body: remoteMessage.notification?.body || '',
      data: (remoteMessage.data as NotificationData) || { type: 'SYSTEM_ALERT', timestamp: new Date().toISOString(), user_id: '' },
      timestamp: new Date(),
      read: false,
    };

    // Store notification
    this.storeNotification(notification);

    // Notify listeners
    this.notificationListeners.forEach((listener) => listener(notification));

    // Show in-app alert (optional - you might use a custom UI instead)
    if (remoteMessage.notification) {
      Alert.alert(
        notification.title,
        notification.body,
        [{ text: 'OK' }],
        { cancelable: true }
      );
    }
  }

  /**
   * Handle notification opened (user tapped notification)
   */
  handleNotificationOpened(remoteMessage: {
    notification?: { title?: string; body?: string };
    data?: NotificationData;
  }): void {
    console.log('[Notifications] Notification opened:', remoteMessage);

    const data = remoteMessage.data;
    if (data?.action) {
      // Navigate based on action
      this.navigateByAction(data.action, data);
    }
  }

  /**
   * Navigate based on notification action
   */
  navigateByAction(action: string, data: NotificationData): void {
    // This would use React Navigation
    // For example: navigation.navigate('TradingScreen', { symbol: data.symbol });
    
    switch (action) {
      case 'OPEN_SIGNAL':
        console.log('[Notifications] Navigate to signal:', data.symbol);
        // navigate to signals screen
        break;
      case 'OPEN_TRADE':
        console.log('[Notifications] Navigate to trade');
        // navigate to trades screen
        break;
      case 'OPEN_HISTORY':
        console.log('[Notifications] Navigate to history');
        // navigate to history screen
        break;
      case 'OPEN_ROBOT':
        console.log('[Notifications] Navigate to robot:', data.robot_id);
        // navigate to robot screen
        break;
      case 'OPEN_ACCOUNT':
        console.log('[Notifications] Navigate to account');
        // navigate to account screen
        break;
      default:
        console.log('[Notifications] Unknown action:', action);
    }
  }

  /**
   * Store notification locally
   */
  async storeNotification(notification: LocalNotification): Promise<void> {
    try {
      const stored = await AsyncStorage.getItem(NOTIFICATIONS_KEY);
      const notifications: LocalNotification[] = stored ? JSON.parse(stored) : [];
      
      notifications.unshift(notification);
      
      // Keep only last 100 notifications
      const trimmed = notifications.slice(0, 100);
      
      await AsyncStorage.setItem(NOTIFICATIONS_KEY, JSON.stringify(trimmed));
    } catch (error) {
      console.error('[Notifications] Failed to store notification:', error);
    }
  }

  /**
   * Get stored notifications
   */
  async getStoredNotifications(): Promise<LocalNotification[]> {
    try {
      const stored = await AsyncStorage.getItem(NOTIFICATIONS_KEY);
      return stored ? JSON.parse(stored) : [];
    } catch (error) {
      console.error('[Notifications] Failed to get notifications:', error);
      return [];
    }
  }

  /**
   * Mark notification as read
   */
  async markAsRead(notificationId: string): Promise<void> {
    try {
      const notifications = await this.getStoredNotifications();
      const updated = notifications.map((n) =>
        n.id === notificationId ? { ...n, read: true } : n
      );
      await AsyncStorage.setItem(NOTIFICATIONS_KEY, JSON.stringify(updated));
    } catch (error) {
      console.error('[Notifications] Failed to mark as read:', error);
    }
  }

  /**
   * Clear all notifications
   */
  async clearAll(): Promise<void> {
    try {
      await AsyncStorage.removeItem(NOTIFICATIONS_KEY);
    } catch (error) {
      console.error('[Notifications] Failed to clear notifications:', error);
    }
  }

  /**
   * Get unread count
   */
  async getUnreadCount(): Promise<number> {
    const notifications = await this.getStoredNotifications();
    return notifications.filter((n) => !n.read).length;
  }

  /**
   * Add notification listener
   */
  addListener(listener: (notification: LocalNotification) => void): () => void {
    this.notificationListeners.push(listener);
    
    // Return unsubscribe function
    return () => {
      this.notificationListeners = this.notificationListeners.filter(
        (l) => l !== listener
      );
    };
  }

  /**
   * Unregister from push notifications
   */
  async unregister(): Promise<void> {
    try {
      if (this.fcmToken) {
        // Call backend to unregister
        // await apiService.delete(`/push/unregister/${tokenId}`);
        
        await AsyncStorage.removeItem(FCM_TOKEN_KEY);
        this.fcmToken = null;
      }
    } catch (error) {
      console.error('[Notifications] Failed to unregister:', error);
    }
  }

  /**
   * Send test notification (for debugging)
   */
  async sendTestNotification(): Promise<void> {
    try {
      await apiService.post('/push/test', {
        title: 'Test Notification',
        body: 'This is a test notification from RobotTraderHub',
        notification_type: 'SYSTEM_ALERT',
      });
    } catch (error) {
      console.error('[Notifications] Failed to send test:', error);
    }
  }
}

// Export singleton instance
export const notificationService = new NotificationService();

// Export default for convenience
export default notificationService;

