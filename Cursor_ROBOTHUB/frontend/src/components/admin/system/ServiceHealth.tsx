import React from 'react';
import { Card, Table, Tag, Progress } from 'antd';
import { CheckCircleOutlined, CloseCircleOutlined, WarningOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface ServiceHealth {
  name: string;
  status: 'healthy' | 'degraded' | 'down';
  latency: number;
  errorRate: number;
  uptime: number;
}

interface ServiceHealthProps {
  services: ServiceHealth[];
  loading?: boolean;
}

const ServiceHealthComponent: React.FC<ServiceHealthProps> = ({ services, loading }) => {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'degraded':
        return <WarningOutlined style={{ color: '#faad14' }} />;
      case 'down':
        return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
      default:
        return null;
    }
  };

  const getStatusColor = (status: string): string => {
    const colorMap: Record<string, string> = {
      healthy: 'green',
      degraded: 'orange',
      down: 'red',
    };
    return colorMap[status] || 'default';
  };

  const columns: ColumnsType<ServiceHealth> = [
    {
      title: 'Service',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record: ServiceHealth) => (
        <span>
          {getStatusIcon(record.status)} {name}
        </span>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{status.toUpperCase()}</Tag>
      ),
    },
    {
      title: 'Latency',
      dataIndex: 'latency',
      key: 'latency',
      render: (latency: number) => `${latency}ms`,
    },
    {
      title: 'Error Rate',
      dataIndex: 'errorRate',
      key: 'errorRate',
      render: (rate: number) => (
        <span style={{ color: rate > 5 ? 'red' : rate > 1 ? 'orange' : 'green' }}>
          {rate.toFixed(2)}%
        </span>
      ),
    },
    {
      title: 'Uptime',
      dataIndex: 'uptime',
      key: 'uptime',
      render: (uptime: number) => (
        <Progress
          percent={uptime}
          size="small"
          status={uptime >= 99.9 ? 'success' : uptime >= 99 ? 'normal' : 'exception'}
        />
      ),
    },
  ];

  return (
    <Card title="Service Health" loading={loading}>
      <Table
        columns={columns}
        dataSource={services}
        rowKey="name"
        pagination={false}
      />
    </Card>
  );
};

export default ServiceHealthComponent;

