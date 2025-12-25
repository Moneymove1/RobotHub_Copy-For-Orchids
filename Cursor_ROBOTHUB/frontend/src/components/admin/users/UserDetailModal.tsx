import React, { useEffect } from 'react';
import {
  Modal,
  Descriptions,
  Tag,
  Tabs,
  Table,
  Statistic,
  Row,
  Col,
  Card,
} from 'antd';
import { User } from '../../../types';

const { TabPane } = Tabs;

interface UserDetailModalProps {
  visible: boolean;
  user: User | null;
  onClose: () => void;
}

const UserDetailModal: React.FC<UserDetailModalProps> = ({
  visible,
  user,
  onClose,
}) => {
  if (!user) return null;

  const getStatusColor = (status: string): string => {
    const colorMap: Record<string, string> = {
      active: 'green',
      suspended: 'orange',
      banned: 'red',
      deleted: 'default',
    };
    return colorMap[status] || 'default';
  };

  // TODO: Load user statistics, trades, subscriptions, etc.
  const userStats = {
    totalTrades: 0,
    totalRevenue: 0,
    activeRobots: 0,
    activeSubscriptions: 0,
  };

  const recentTrades = [];
  const subscriptions = [];

  return (
    <Modal
      title={`User Details: ${user.email}`}
      visible={visible}
      onCancel={onClose}
      footer={null}
      width={900}
    >
      <Tabs defaultActiveKey="1">
        <TabPane tab="Overview" key="1">
          <Descriptions bordered column={2} style={{ marginBottom: '24px' }}>
            <Descriptions.Item label="Email">{user.email}</Descriptions.Item>
            <Descriptions.Item label="Status">
              <Tag color={getStatusColor(user.status)}>
                {user.status.toUpperCase()}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="First Name">
              {user.first_name || 'N/A'}
            </Descriptions.Item>
            <Descriptions.Item label="Last Name">
              {user.last_name || 'N/A'}
            </Descriptions.Item>
            <Descriptions.Item label="Email Verified">
              <Tag color={user.email_verified ? 'green' : 'orange'}>
                {user.email_verified ? 'Verified' : 'Unverified'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="2FA Enabled">
              <Tag color={user.two_factor_enabled ? 'blue' : 'default'}>
                {user.two_factor_enabled ? 'Enabled' : 'Disabled'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Created At">
              {new Date(user.created_at).toLocaleString()}
            </Descriptions.Item>
            <Descriptions.Item label="Last Login">
              {user.last_login
                ? new Date(user.last_login).toLocaleString()
                : 'Never'}
            </Descriptions.Item>
          </Descriptions>

          <Row gutter={[16, 16]}>
            <Col xs={24} sm={12} md={6}>
              <Card>
                <Statistic
                  title="Total Trades"
                  value={userStats.totalTrades}
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <Card>
                <Statistic
                  title="Total Revenue"
                  value={userStats.totalRevenue}
                  prefix="$"
                  precision={2}
                  valueStyle={{ color: '#3f8600' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <Card>
                <Statistic
                  title="Active Robots"
                  value={userStats.activeRobots}
                  valueStyle={{ color: '#fa8c16' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={12} md={6}>
              <Card>
                <Statistic
                  title="Active Subscriptions"
                  value={userStats.activeSubscriptions}
                  valueStyle={{ color: '#722ed1' }}
                />
              </Card>
            </Col>
          </Row>
        </TabPane>

        <TabPane tab="Trades" key="2">
          <Table
            dataSource={recentTrades}
            columns={[
              { title: 'Symbol', dataIndex: 'symbol', key: 'symbol' },
              { title: 'Type', dataIndex: 'direction', key: 'direction' },
              {
                title: 'Entry Price',
                dataIndex: 'entry_price',
                key: 'entry_price',
                render: (price: number) => `$${price.toFixed(5)}`,
              },
              {
                title: 'P&L',
                dataIndex: 'pnl',
                key: 'pnl',
                render: (pnl: number) => (
                  <span style={{ color: pnl >= 0 ? 'green' : 'red' }}>
                    ${pnl?.toFixed(2) || '0.00'}
                  </span>
                ),
              },
              {
                title: 'Status',
                dataIndex: 'status',
                key: 'status',
                render: (status: string) => <Tag>{status}</Tag>,
              },
              {
                title: 'Date',
                dataIndex: 'entry_time',
                key: 'entry_time',
                render: (date: string) => new Date(date).toLocaleString(),
              },
            ]}
            pagination={{ pageSize: 10 }}
            rowKey="id"
          />
        </TabPane>

        <TabPane tab="Subscriptions" key="3">
          <Table
            dataSource={subscriptions}
            columns={[
              { title: 'Product', dataIndex: 'product_name', key: 'product_name' },
              {
                title: 'Status',
                dataIndex: 'status',
                key: 'status',
                render: (status: string) => <Tag>{status}</Tag>,
              },
              {
                title: 'Start Date',
                dataIndex: 'current_period_start',
                key: 'current_period_start',
                render: (date: string) => new Date(date).toLocaleDateString(),
              },
              {
                title: 'End Date',
                dataIndex: 'current_period_end',
                key: 'current_period_end',
                render: (date: string) => new Date(date).toLocaleDateString(),
              },
            ]}
            pagination={{ pageSize: 10 }}
            rowKey="id"
          />
        </TabPane>
      </Tabs>
    </Modal>
  );
};

export default UserDetailModal;

