import React from 'react';
import { Card, List, Tag, Empty } from 'antd';
import { WarningOutlined, InfoCircleOutlined, CloseCircleOutlined } from '@ant-design/icons';

interface Alert {
  id: string;
  severity: 'critical' | 'warning' | 'info';
  message: string;
  timestamp: string;
}

interface AlertsPanelProps {
  alerts: Alert[];
  loading?: boolean;
}

const AlertsPanel: React.FC<AlertsPanelProps> = ({ alerts, loading }) => {
  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'critical':
        return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
      case 'warning':
        return <WarningOutlined style={{ color: '#faad14' }} />;
      case 'info':
        return <InfoCircleOutlined style={{ color: '#1890ff' }} />;
      default:
        return null;
    }
  };

  const getSeverityColor = (severity: string): string => {
    const colorMap: Record<string, string> = {
      critical: 'red',
      warning: 'orange',
      info: 'blue',
    };
    return colorMap[severity] || 'default';
  };

  if (alerts.length === 0) {
    return (
      <Card title="Active Alerts" loading={loading}>
        <Empty description="No active alerts" />
      </Card>
    );
  }

  return (
    <Card title="Active Alerts" loading={loading}>
      <List
        dataSource={alerts}
        renderItem={(alert) => (
          <List.Item>
            <List.Item.Meta
              avatar={getSeverityIcon(alert.severity)}
              title={
                <span>
                  <Tag color={getSeverityColor(alert.severity)}>
                    {alert.severity.toUpperCase()}
                  </Tag>
                  {alert.message}
                </span>
              }
              description={new Date(alert.timestamp).toLocaleString()}
            />
          </List.Item>
        )}
      />
    </Card>
  );
};

export default AlertsPanel;

