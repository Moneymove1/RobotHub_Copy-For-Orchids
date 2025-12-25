/**
 * Announcement Banner Component
 * Displays system-wide announcements at the top of pages
 */
import React, { useState, useEffect, useCallback } from 'react';
import { Alert, Button, Space, Typography } from 'antd';
import {
  InfoCircleOutlined,
  WarningOutlined,
  CloseCircleOutlined,
  CheckCircleOutlined,
  CloseOutlined,
} from '@ant-design/icons';
import { useLocation } from 'react-router-dom';
import api from '../../services/api';

const { Link } = Typography;

// ============================================================================
// TYPES
// ============================================================================

interface Announcement {
  id: string;
  title: string;
  body: string;
  level: 'info' | 'warning' | 'critical' | 'success';
  is_dismissible: boolean;
  cta_text?: string;
  cta_url?: string;
  priority: number;
}

interface AnnouncementBannerProps {
  /** Maximum number of announcements to show */
  maxVisible?: number;
  /** Whether to show on current page */
  enabled?: boolean;
  /** Custom class name */
  className?: string;
}

// ============================================================================
// LEVEL MAPPING
// ============================================================================

const levelToType: Record<string, 'info' | 'warning' | 'error' | 'success'> = {
  info: 'info',
  warning: 'warning',
  critical: 'error',
  success: 'success',
};

const levelToIcon: Record<string, React.ReactNode> = {
  info: <InfoCircleOutlined />,
  warning: <WarningOutlined />,
  critical: <CloseCircleOutlined />,
  success: <CheckCircleOutlined />,
};

// ============================================================================
// COMPONENT
// ============================================================================

const AnnouncementBanner: React.FC<AnnouncementBannerProps> = ({
  maxVisible = 3,
  enabled = true,
  className,
}) => {
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const location = useLocation();

  const fetchAnnouncements = useCallback(async () => {
    if (!enabled) return;

    try {
      const response = await api.get('/api/announcements/active', {
        params: { page: location.pathname },
      });
      setAnnouncements(response.data);
    } catch (error) {
      console.error('Failed to fetch announcements:', error);
    }
  }, [enabled, location.pathname]);

  useEffect(() => {
    fetchAnnouncements();
  }, [fetchAnnouncements]);

  const handleDismiss = async (id: string) => {
    try {
      await api.post(`/api/announcements/${id}/dismiss`);
      setDismissed(prev => new Set(prev).add(id));
    } catch (error) {
      console.error('Failed to dismiss announcement:', error);
      // Still dismiss locally even if API fails
      setDismissed(prev => new Set(prev).add(id));
    }
  };

  // Filter out dismissed announcements
  const visibleAnnouncements = announcements
    .filter(a => !dismissed.has(a.id))
    .slice(0, maxVisible);

  if (visibleAnnouncements.length === 0) {
    return null;
  }

  return (
    <div className={className} style={{ marginBottom: 16 }}>
      <Space direction="vertical" style={{ width: '100%' }} size={8}>
        {visibleAnnouncements.map(announcement => (
          <Alert
            key={announcement.id}
            type={levelToType[announcement.level] || 'info'}
            icon={levelToIcon[announcement.level]}
            showIcon
            closable={announcement.is_dismissible}
            onClose={() => handleDismiss(announcement.id)}
            closeIcon={<CloseOutlined />}
            message={
              <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                <span>
                  <strong>{announcement.title}</strong>
                  {announcement.body && (
                    <span style={{ marginLeft: 8, opacity: 0.8 }}>
                      {announcement.body}
                    </span>
                  )}
                </span>
                {announcement.cta_text && announcement.cta_url && (
                  <Button
                    type="link"
                    size="small"
                    href={announcement.cta_url}
                    target={announcement.cta_url.startsWith('http') ? '_blank' : undefined}
                  >
                    {announcement.cta_text}
                  </Button>
                )}
              </Space>
            }
            style={{
              borderRadius: 4,
            }}
          />
        ))}
      </Space>
    </div>
  );
};

export default AnnouncementBanner;
export { AnnouncementBanner };

