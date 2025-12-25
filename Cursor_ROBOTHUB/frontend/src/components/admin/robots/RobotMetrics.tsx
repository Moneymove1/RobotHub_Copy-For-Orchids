import React from 'react';
import { Card, Row, Col, Statistic, Table, Tag, Progress } from 'antd';
import {
  RobotOutlined,
  DollarOutlined,
  RiseOutlined,
  FallOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { Robot } from '../../../types';

interface RobotMetricsProps {
  robots: Robot[];
}

const RobotMetrics: React.FC<RobotMetricsProps> = ({ robots }) => {
  const activeRobots = robots.filter((r) => r.status === 'active');
  const totalRevenue = robots.reduce((sum, r) => sum + (r.total_pnl || 0), 0);
  const avgWinRate =
    robots.length > 0
      ? robots.reduce((sum, r) => sum + (r.win_rate || 0), 0) / robots.length
      : 0;

  const topRobots = [...robots]
    .sort((a, b) => (b.total_pnl || 0) - (a.total_pnl || 0))
    .slice(0, 10);

  const columns: ColumnsType<Robot> = [
    {
      title: 'Robot ID',
      dataIndex: 'id',
      key: 'id',
      render: (id: string) => id.substring(0, 8) + '...',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const colorMap: Record<string, string> = {
          active: 'green',
          inactive: 'default',
          paused: 'orange',
          error: 'red',
          maintenance: 'blue',
        };
        return <Tag color={colorMap[status] || 'default'}>{status.toUpperCase()}</Tag>;
      },
    },
    {
      title: 'Total Trades',
      dataIndex: 'total_trades',
      key: 'total_trades',
    },
    {
      title: 'Win Rate',
      dataIndex: 'win_rate',
      key: 'win_rate',
      render: (rate: number) => (
        <div>
          <Progress
            percent={rate}
            size="small"
            status={rate >= 50 ? 'success' : rate >= 40 ? 'normal' : 'exception'}
          />
          <span>{rate.toFixed(2)}%</span>
        </div>
      ),
    },
    {
      title: 'Total P&L',
      dataIndex: 'total_pnl',
      key: 'total_pnl',
      render: (pnl: number) => (
        <span style={{ color: pnl >= 0 ? 'green' : 'red' }}>
          ${pnl?.toFixed(2) || '0.00'}
        </span>
      ),
    },
    {
      title: 'Balance',
      dataIndex: 'balance',
      key: 'balance',
      render: (balance: number) => `$${balance.toFixed(2)}`,
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Total Robots"
              value={robots.length}
              prefix={<RobotOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Active Robots"
              value={activeRobots.length}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Total Revenue"
              value={totalRevenue}
              prefix={<DollarOutlined />}
              precision={2}
              valueStyle={{ color: totalRevenue >= 0 ? '#3f8600' : '#cf1322' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Average Win Rate"
              value={avgWinRate}
              suffix="%"
              prefix={avgWinRate >= 50 ? <RiseOutlined /> : <FallOutlined />}
              precision={2}
              valueStyle={{
                color: avgWinRate >= 50 ? '#3f8600' : avgWinRate >= 40 ? '#fa8c16' : '#cf1322',
              }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="Top Performing Robots">
        <Table
          columns={columns}
          dataSource={topRobots}
          rowKey="id"
          pagination={false}
        />
      </Card>
    </div>
  );
};

export default RobotMetrics;

