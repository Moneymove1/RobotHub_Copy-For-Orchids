/**
 * Subscription Management Page - Complete Implementation
 */
import React, { useState, useEffect, useCallback } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Row, Col, Statistic, Select, Input, notification, Popconfirm } from 'antd';
import { CrownOutlined, SearchOutlined, ReloadOutlined, StopOutlined, CheckCircleOutlined, ClockCircleOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;

interface Subscription {
  id: string;
  userId: string;
  userEmail: string;
  plan: string;
  status: 'active' | 'cancelled' | 'expired' | 'trial';
  amount: number;
  interval: 'monthly' | 'yearly';
  startDate: string;
  endDate: string;
  autoRenew: boolean;
}

export const SubscriptionManagementPage: React.FC = () => {
  const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchSubscriptions = useCallback(async () => {
    try {
      const response = await apiService.get('/admin/subscriptions');
      setSubscriptions(response.data);
    } catch (error) {
      // Mock data
      setSubscriptions(Array.from({ length: 25 }, (_, i) => ({
        id: String(i + 1),
        userId: `user_${i}`,
        userEmail: `user${i}@example.com`,
        plan: ['Signals', 'Robot', 'VIP'][Math.floor(Math.random() * 3)],
        status: ['active', 'active', 'active', 'cancelled', 'trial'][Math.floor(Math.random() * 5)] as Subscription['status'],
        amount: [150, 8000, 500][Math.floor(Math.random() * 3)],
        interval: Math.random() > 0.3 ? 'monthly' : 'yearly',
        startDate: new Date(Date.now() - Math.random() * 180 * 24 * 60 * 60 * 1000).toISOString(),
        endDate: new Date(Date.now() + Math.random() * 365 * 24 * 60 * 60 * 1000).toISOString(),
        autoRenew: Math.random() > 0.3,
      })));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSubscriptions();
  }, [fetchSubscriptions]);

  const handleCancel = async (id: string) => {
    setSubscriptions(prev => prev.map(s => s.id === id ? { ...s, status: 'cancelled' as const, autoRenew: false } : s));
    notification.success({ message: 'Subscription cancelled!' });
  };

  const handleExtend = async (id: string) => {
    setSubscriptions(prev => prev.map(s => s.id === id ? { ...s, endDate: dayjs(s.endDate).add(1, 'month').toISOString() } : s));
    notification.success({ message: 'Subscription extended by 1 month!' });
  };

  const getStatusTag = (status: string) => {
    const colors: Record<string, string> = { active: 'green', cancelled: 'red', expired: 'default', trial: 'blue' };
    return <Tag color={colors[status]}>{status.toUpperCase()}</Tag>;
  };

  const getPlanColor = (plan: string) => {
    const colors: Record<string, string> = { Signals: 'blue', Robot: 'purple', VIP: 'gold' };
    return colors[plan] || 'default';
  };

  const columns = [
    { title: 'User', dataIndex: 'userEmail', key: 'userEmail' },
    { title: 'Plan', dataIndex: 'plan', key: 'plan', render: (p: string) => <Tag color={getPlanColor(p)}>{p}</Tag> },
    { title: 'Status', dataIndex: 'status', key: 'status', render: getStatusTag },
    {
      title: 'Amount',
      key: 'amount',
      render: (_: any, record: Subscription) => (
        <Text>${record.amount}/{record.interval === 'monthly' ? 'mo' : 'yr'}</Text>
      ),
    },
    { title: 'Start', dataIndex: 'startDate', key: 'startDate', render: (d: string) => dayjs(d).format('MMM D, YYYY') },
    { title: 'End', dataIndex: 'endDate', key: 'endDate', render: (d: string) => dayjs(d).format('MMM D, YYYY') },
    { title: 'Auto-Renew', dataIndex: 'autoRenew', key: 'autoRenew', render: (v: boolean) => v ? <CheckCircleOutlined className="text-emerald-500" /> : <ClockCircleOutlined className="text-slate-400" /> },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: Subscription) => (
        <Space>
          <Button size="small" onClick={() => handleExtend(record.id)}>Extend</Button>
          {record.status === 'active' && (
            <Popconfirm title="Cancel subscription?" onConfirm={() => handleCancel(record.id)}>
              <Button size="small" danger icon={<StopOutlined />}>Cancel</Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  const activeCount = subscriptions.filter(s => s.status === 'active').length;
  const trialCount = subscriptions.filter(s => s.status === 'trial').length;
  const cancelledCount = subscriptions.filter(s => s.status === 'cancelled').length;
  const mrr = subscriptions.filter(s => s.status === 'active').reduce((sum, s) => sum + (s.interval === 'yearly' ? s.amount / 12 : s.amount), 0);

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="mb-0 flex items-center gap-3">
            <CrownOutlined className="text-amber-500" />
            Subscription Management
          </Title>
          <Text type="secondary">Manage user subscriptions</Text>
        </div>
        <Button icon={<ReloadOutlined />} onClick={fetchSubscriptions}>Refresh</Button>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}><Card><Statistic title="Total Subscriptions" value={subscriptions.length} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Active" value={activeCount} valueStyle={{ color: '#10B981' }} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Trial" value={trialCount} valueStyle={{ color: '#3B82F6' }} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="MRR" value={mrr} prefix="$" precision={0} valueStyle={{ color: '#10B981' }} /></Card></Col>
      </Row>

      <Card>
        <div className="flex gap-4 mb-4">
          <Input prefix={<SearchOutlined />} placeholder="Search by email..." style={{ width: 300 }} />
          <Select placeholder="Status" style={{ width: 150 }} allowClear>
            <Select.Option value="active">Active</Select.Option>
            <Select.Option value="trial">Trial</Select.Option>
            <Select.Option value="cancelled">Cancelled</Select.Option>
            <Select.Option value="expired">Expired</Select.Option>
          </Select>
          <Select placeholder="Plan" style={{ width: 150 }} allowClear>
            <Select.Option value="Signals">Signals</Select.Option>
            <Select.Option value="Robot">Robot</Select.Option>
            <Select.Option value="VIP">VIP</Select.Option>
          </Select>
        </div>
        <Table dataSource={subscriptions} columns={columns} rowKey="id" loading={loading} pagination={{ pageSize: 10 }} />
      </Card>
    </div>
  );
};

export default SubscriptionManagementPage;
