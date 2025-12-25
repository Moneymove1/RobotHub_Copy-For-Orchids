import React from 'react';
import { Card, Row, Col, Statistic, Progress } from 'antd';
import {
  DashboardOutlined,
  DatabaseOutlined,
  CloudServerOutlined,
  ApiOutlined,
} from '@ant-design/icons';

interface ServerMetrics {
  cpu: number;
  memory: number;
  disk: number;
  network: {
    inbound: number;
    outbound: number;
  };
}

interface ServerMonitorProps {
  metrics: ServerMetrics;
  loading?: boolean;
}

const ServerMonitor: React.FC<ServerMonitorProps> = ({ metrics, loading }) => {
  const getProgressStatus = (value: number): 'success' | 'normal' | 'exception' => {
    if (value < 60) return 'success';
    if (value < 80) return 'normal';
    return 'exception';
  };

  return (
    <Card title="Server Metrics" loading={loading}>
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="CPU Usage"
              value={metrics.cpu}
              suffix="%"
              prefix={<CloudServerOutlined />}
              valueStyle={{ color: metrics.cpu > 80 ? '#cf1322' : '#3f8600' }}
            />
            <Progress
              percent={metrics.cpu}
              status={getProgressStatus(metrics.cpu)}
              size="small"
              style={{ marginTop: '8px' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Memory Usage"
              value={metrics.memory}
              suffix="%"
              prefix={<DatabaseOutlined />}
              valueStyle={{ color: metrics.memory > 80 ? '#cf1322' : '#3f8600' }}
            />
            <Progress
              percent={metrics.memory}
              status={getProgressStatus(metrics.memory)}
              size="small"
              style={{ marginTop: '8px' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Disk Usage"
              value={metrics.disk}
              suffix="%"
              prefix={<DashboardOutlined />}
              valueStyle={{ color: metrics.disk > 80 ? '#cf1322' : '#3f8600' }}
            />
            <Progress
              percent={metrics.disk}
              status={getProgressStatus(metrics.disk)}
              size="small"
              style={{ marginTop: '8px' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Network Inbound"
              value={metrics.network.inbound}
              suffix="MB/s"
              prefix={<ApiOutlined />}
            />
            <div style={{ marginTop: '8px', fontSize: '12px', color: '#888' }}>
              Outbound: {metrics.network.outbound} MB/s
            </div>
          </Card>
        </Col>
      </Row>
    </Card>
  );
};

export default ServerMonitor;

