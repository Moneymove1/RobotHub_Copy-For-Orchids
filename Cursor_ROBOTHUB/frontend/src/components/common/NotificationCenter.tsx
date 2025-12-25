/**
 * Notification Center Component
 * Displays and manages user notifications
 */
import React, { useState, useEffect } from 'react';
import { Badge, Dropdown, Button, List, Typography, Empty, Spin, message } from 'antd';
import { BellOutlined, CheckOutlined, DeleteOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';
import { useWebSocket } from '../../hooks/useWebSocket';
import { formatDistanceToNow } from 'date-fns';

const { Text } = Typography;

interface Notification {
  id: string;
  type: string;
  title: string;
  message: string;
  data?: any;
  read: boolean;
  createdAt: string;
}

const NotificationCenter: React.FC = () => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  
  const { lastMessage } = useWebSocket();

  // Fetch notifications
  const fetchNotifications = async () => {
    setIsLoading(true);
    try {
      const response = await apiService.get('/notifications?limit=20');
      setNotifications(response.data);
      setUnreadCount(response.data.filter((n: Notification) => !n.read).length);
    } catch (error) {
      console.error('Failed to fetch notifications:', error);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle real-time notifications
  useEffect(() => {
    if (lastMessage?.type === 'notification') {
      const newNotification = {
        id: lastMessage.payload.id || Date.now().toString(),
        type: lastMessage.payload.notificationType,
        title: lastMessage.payload.title,
        message: lastMessage.payload.message,
        data: lastMessage.payload.data,
        read: false,
        createdAt: new Date().toISOString(),
      };
      
      setNotifications(prev => [newNotification, ...prev]);
      setUnreadCount(prev => prev + 1);
      
      // Show toast
      message.info({
        content: newNotification.title,
        duration: 3,
      });
    }
  }, [lastMessage]);

  // Fetch on mount
  useEffect(() => {
    fetchNotifications();
  }, []);

  // Mark as read
  const markAsRead = async (ids: string[]) => {
    try {
      await apiService.post('/notifications/mark-read', { notificationIds: ids });
      setNotifications(prev =>
        prev.map(n => (ids.includes(n.id) ? { ...n, read: true } : n))
      );
      setUnreadCount(prev => Math.max(0, prev - ids.length));
    } catch (error) {
      console.error('Failed to mark as read:', error);
    }
  };

  // Mark all as read
  const markAllAsRead = async () => {
    try {
      await apiService.post('/notifications/mark-all-read');
      setNotifications(prev => prev.map(n => ({ ...n, read: true })));
      setUnreadCount(0);
    } catch (error) {
      console.error('Failed to mark all as read:', error);
    }
  };

  // Delete notification
  const deleteNotification = async (id: string) => {
    try {
      await apiService.delete(`/notifications/${id}`);
      setNotifications(prev => prev.filter(n => n.id !== id));
      const wasUnread = notifications.find(n => n.id === id && !n.read);
      if (wasUnread) {
        setUnreadCount(prev => Math.max(0, prev - 1));
      }
    } catch (error) {
      console.error('Failed to delete notification:', error);
    }
  };

  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'trade':
        return '📊';
      case 'signal':
        return '📡';
      case 'payment':
        return '💳';
      case 'system':
        return '⚙️';
      default:
        return '🔔';
    }
  };

  const dropdownContent = (
    <div className="w-96 max-h-96 overflow-y-auto bg-slate-800 rounded-lg shadow-xl border border-slate-700">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-slate-700">
        <Text className="text-white font-semibold">Notifications</Text>
        {unreadCount > 0 && (
          <Button type="link" size="small" onClick={markAllAsRead}>
            Mark all as read
          </Button>
        )}
      </div>

      {/* Notifications list */}
      {isLoading ? (
        <div className="p-8 text-center">
          <Spin />
        </div>
      ) : notifications.length === 0 ? (
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="No notifications"
          className="py-8"
        />
      ) : (
        <List
          dataSource={notifications}
          renderItem={(item) => (
            <List.Item
              className={`!px-4 !py-3 cursor-pointer hover:bg-slate-700/50 ${
                !item.read ? 'bg-slate-700/30' : ''
              }`}
              onClick={() => {
                if (!item.read) {
                  markAsRead([item.id]);
                }
              }}
              actions={[
                <Button
                  type="text"
                  size="small"
                  icon={<DeleteOutlined />}
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteNotification(item.id);
                  }}
                />,
              ]}
            >
              <List.Item.Meta
                avatar={
                  <span className="text-xl">{getNotificationIcon(item.type)}</span>
                }
                title={
                  <div className="flex items-center gap-2">
                    <Text className="text-white">{item.title}</Text>
                    {!item.read && (
                      <span className="w-2 h-2 rounded-full bg-emerald-400" />
                    )}
                  </div>
                }
                description={
                  <div>
                    <Text className="text-slate-400 text-sm block">
                      {item.message}
                    </Text>
                    <Text className="text-slate-500 text-xs">
                      {formatDistanceToNow(new Date(item.createdAt), { addSuffix: true })}
                    </Text>
                  </div>
                }
              />
            </List.Item>
          )}
        />
      )}
    </div>
  );

  return (
    <Dropdown
      dropdownRender={() => dropdownContent}
      trigger={['click']}
      open={isOpen}
      onOpenChange={setIsOpen}
      placement="bottomRight"
    >
      <Badge count={unreadCount} size="small">
        <Button
          type="text"
          icon={<BellOutlined className="text-slate-300 text-lg" />}
          className="hover:!bg-slate-700"
        />
      </Badge>
    </Dropdown>
  );
};

export default NotificationCenter;
