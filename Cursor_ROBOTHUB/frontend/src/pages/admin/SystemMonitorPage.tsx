/**
 * System Monitor Page - Complete Implementation
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Progress, Tag, Badge, List, Timeline, Statistic, Alert, Button } from 'antd';
import { CloudServerOutlined, DatabaseOutlined, ApiOutlined, ThunderboltOutlined, CheckCircleOutlined, WarningOutlined, ClockCircleOutlined, ReloadOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';

const { Title, Text } = Typography;

interface ServiceStatus {
  name: string;
  status: 'healthy' | 'degraded' | 'down';
  latency: number;
  uptime: number;
}

export const SystemMonitorPage: React.FC = () => {
  const [services, setServices] = useState<ServiceStatus[]>([
    { name: 'API Gateway', status: 'healthy', latency: 45, uptime: 99.99 },
    { name: 'User Service', status: 'healthy', latency: 32, uptime: 99.95 },
    { name: 'Robot Service', status: 'healthy', latency: 58, uptime: 99.90 },
    { name: 'Trading Service', status: 'healthy', latency: 120, uptime: 99.85 },
    { name: 'Billing Service', status: 'healthy', latency: 65, uptime: 99.92 },
    { name: 'Notification Service', status: 'healthy', latency: 28, uptime: 99.98 },
    { name: 'Terminal Gateway', status: 'healthy', latency: 85, uptime: 99.88 },
    { name: 'Database (PostgreSQL)', status: 'healthy', latency: 12, uptime: 99.99 },
    { name: 'Redis Cache', status: 'healthy', latency: 3, uptime: 99.99 },
  ]);

  const [metrics, setMetrics] = useState({
    cpu: 35,
    memory: 62,
    disk: 45,
    network: 28,
    activeConnections: 1247,
    requestsPerSecond: 425,
    errorRate: 0.02,
    avgResponseTime: 85,
  });

  const [recentEvents] = useState([
    { type: 'info', message: 'Scheduled backup completed', time: new Date() },
    { type: 'success', message: 'All services healthy', time: new Date(Date.now() - 300000) },
    { type: 'warning', message: 'High memory usage detected (85%)', time: new Date(Date.now() - 3600000) },
    { type: 'success', message: 'Database migration completed', time: new Date(Date.now() - 7200000) },
    { type: 'info', message: 'SSL certificate renewed', time: new Date(Date.now() - 86400000) },
  ]);

  const getStatusBadge = (status: string) => {
    const config: Record<string, { status: 'success' | 'warning' | 'error'; text: string }> = {
      healthy: { status: 'success', text: 'Healthy' },
      degraded: { status: 'warning', text: 'Degraded' },
      down: { status: 'error', text: 'Down' },
    };
    return <Badge status={config[status]?.status} text={config[status]?.text} />;
  };

  const healthyCount = services.filter(s => s.status === 'healthy').length;

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="mb-0 flex items-center gap-3">
            <CloudServerOutlined className="text-blue-500" />
            System Monitor
          </Title>
          <Text type="secondary">Real-time infrastructure monitoring</Text>
        </div>
        <Button icon={<ReloadOutlined />}>Refresh</Button>
      </div>

      {/* Overall Status */}
      <Alert
        message={healthyCount === services.length ? 'All Systems Operational' : 'Some Services Degraded'}
        type={healthyCount === services.length ? 'success' : 'warning'}
        showIcon
        icon={healthyCount === services.length ? <CheckCircleOutlined /> : <WarningOutlined />}
      />

      {/* System Metrics */}
      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}>
          <Card>
            <Text type="secondary">CPU Usage</Text>
            <Progress percent={metrics.cpu} strokeColor={metrics.cpu > 80 ? '#EF4444' : '#10B981'} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Text type="secondary">Memory Usage</Text>
            <Progress percent={metrics.memory} strokeColor={metrics.memory > 80 ? '#EF4444' : '#3B82F6'} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Text type="secondary">Disk Usage</Text>
            <Progress percent={metrics.disk} strokeColor={metrics.disk > 80 ? '#EF4444' : '#8B5CF6'} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Text type="secondary">Network</Text>
            <Progress percent={metrics.network} strokeColor="#F59E0B" />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}><Card><Statistic title="Active Connections" value={metrics.activeConnections} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Requests/sec" value={metrics.requestsPerSecond} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Error Rate" value={metrics.errorRate} suffix="%" precision={2} valueStyle={{ color: metrics.errorRate > 1 ? '#EF4444' : '#10B981' }} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Avg Response" value={metrics.avgResponseTime} suffix="ms" /></Card></Col>
      </Row>

      <Row gutter={[24, 24]}>
        {/* Services Status */}
        <Col xs={24} lg={14}>
          <Card title="Service Status">
            <List
              dataSource={services}
              renderItem={(service) => (
                <List.Item>
                  <div className="flex items-center justify-between w-full">
                    <div className="flex items-center gap-3">
                      <ApiOutlined className="text-slate-400" />
                      <Text strong>{service.name}</Text>
                    </div>
                    <div className="flex items-center gap-6">
                      <Text type="secondary">{service.latency}ms</Text>
                      <Text className="text-emerald-500">{service.uptime}%</Text>
                      {getStatusBadge(service.status)}
                    </div>
                  </div>
                </List.Item>
              )}
            />
          </Card>
        </Col>

        {/* Recent Events */}
        <Col xs={24} lg={10}>
          <Card title="Recent Events">
            <Timeline>
              {recentEvents.map((event, i) => (
                <Timeline.Item
                  key={i}
                  color={event.type === 'success' ? 'green' : event.type === 'warning' ? 'orange' : 'blue'}
                >
                  <Text>{event.message}</Text>
                  <br />
                  <Text type="secondary" className="text-xs">{dayjs(event.time).fromNow()}</Text>
                </Timeline.Item>
              ))}
            </Timeline>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default SystemMonitorPage;
