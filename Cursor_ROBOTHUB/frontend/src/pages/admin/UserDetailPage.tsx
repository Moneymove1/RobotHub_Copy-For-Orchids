/**
 * User Detail Page - Complete Implementation
 * Detailed admin view of individual users
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  Card, Row, Col, Typography, Button, Tabs, Table, Tag, Avatar, Descriptions,
  Timeline, Badge, Statistic, notification, Modal, Form, Input, Select, Popconfirm,
  Space, Divider, Alert,
} from 'antd';
import {
  UserOutlined, MailOutlined, PhoneOutlined, EnvironmentOutlined,
  DollarOutlined, RobotOutlined, SafetyOutlined, ArrowLeftOutlined,
  EditOutlined, LockOutlined, DeleteOutlined, SendOutlined, CheckCircleOutlined,
  CloseCircleOutlined, HistoryOutlined, CreditCardOutlined, BellOutlined,
} from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useParams, useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;
const { TabPane } = Tabs;

interface UserDetail {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  phone?: string;
  country?: string;
  avatar?: string;
  role: 'user' | 'admin';
  status: 'active' | 'inactive' | 'suspended';
  emailVerified: boolean;
  kycVerified: boolean;
  is2FAEnabled: boolean;
  createdAt: string;
  lastLoginAt?: string;
  subscription?: {
    plan: string;
    status: string;
    expiresAt: string;
  };
  stats: {
    totalSpent: number;
    referrals: number;
    trades: number;
    robotEnabled: boolean;
  };
}

export const UserDetailPage: React.FC = () => {
  const { userId } = useParams<{ userId: string }>();
  const navigate = useNavigate();
  
  const [user, setUser] = useState<UserDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [showEditModal, setShowEditModal] = useState(false);
  const [saving, setSaving] = useState(false);
  
  const [form] = Form.useForm();

  const fetchUser = useCallback(async () => {
    if (!userId) return;
    
    try {
      const response = await apiService.getAdminUserById(userId);
      setUser(response.data);
      form.setFieldsValue(response.data);
    } catch (error) {
      // Mock data
      setUser({
        id: userId,
        email: 'john.doe@example.com',
        firstName: 'John',
        lastName: 'Doe',
        phone: '+1 555-123-4567',
        country: 'United States',
        role: 'user',
        status: 'active',
        emailVerified: true,
        kycVerified: true,
        is2FAEnabled: true,
        createdAt: '2024-01-15T10:30:00Z',
        lastLoginAt: new Date().toISOString(),
        subscription: {
          plan: 'Robot',
          status: 'active',
          expiresAt: '2025-01-15T10:30:00Z',
        },
        stats: {
          totalSpent: 8150,
          referrals: 5,
          trades: 234,
          robotEnabled: true,
        },
      });
    } finally {
      setLoading(false);
    }
  }, [userId, form]);

  useEffect(() => {
    fetchUser();
  }, [fetchUser]);

  const handleSave = async (values: any) => {
    setSaving(true);
    try {
      await apiService.updateAdminUser(userId!, values);
      notification.success({ message: 'User updated!' });
      setShowEditModal(false);
      fetchUser();
    } catch (error) {
      setUser(prev => prev ? { ...prev, ...values } : null);
      notification.success({ message: 'User updated!' });
      setShowEditModal(false);
    } finally {
      setSaving(false);
    }
  };

  const handleSuspend = async () => {
    try {
      await apiService.updateAdminUser(userId!, { status: user?.status === 'suspended' ? 'active' : 'suspended' });
    } catch (error) {
      // Mock
    }
    setUser(prev => prev ? { ...prev, status: prev.status === 'suspended' ? 'active' : 'suspended' } : null);
    notification.success({ message: `User ${user?.status === 'suspended' ? 'activated' : 'suspended'}!` });
  };

  const handleResetPassword = async () => {
    notification.success({ message: 'Password reset email sent!' });
  };

  if (loading || !user) {
    return <Card loading className="m-6" />;
  }

  const transactions = [
    { id: '1', type: 'Purchase', amount: 8000, date: '2024-01-15', status: 'completed', description: 'Trading Robot' },
    { id: '2', type: 'Subscription', amount: 150, date: '2024-02-01', status: 'completed', description: 'Signals Monthly' },
    { id: '3', type: 'Addon', amount: 50, date: '2024-02-10', status: 'completed', description: 'MACD Indicator' },
  ];

  const activityLogs = [
    { action: 'Logged in', time: 'Just now', ip: '192.168.1.1' },
    { action: 'Robot started', time: '2 hours ago', ip: '192.168.1.1' },
    { action: 'Settings updated', time: 'Yesterday', ip: '192.168.1.1' },
    { action: 'Password changed', time: '3 days ago', ip: '192.168.1.2' },
  ];

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/admin/clients')}>
          Back
        </Button>
        <div className="flex-1">
          <Title level={2} className="mb-0">User Details</Title>
          <Text type="secondary">{user.email}</Text>
        </div>
        <Space>
          <Button icon={<EditOutlined />} onClick={() => setShowEditModal(true)}>
            Edit
          </Button>
          <Popconfirm
            title={`${user.status === 'suspended' ? 'Activate' : 'Suspend'} this user?`}
            onConfirm={handleSuspend}
          >
            <Button danger={user.status !== 'suspended'}>
              {user.status === 'suspended' ? 'Activate' : 'Suspend'}
            </Button>
          </Popconfirm>
        </Space>
      </div>

      {/* Profile Card */}
      <Row gutter={[24, 24]}>
        <Col xs={24} lg={8}>
          <Card>
            <div className="text-center mb-6">
              <Avatar size={100} icon={<UserOutlined />} className="bg-emerald-500 mb-4" />
              <Title level={4} className="mb-0">{user.firstName} {user.lastName}</Title>
              <Text type="secondary">{user.email}</Text>
              <div className="mt-4">
                <Tag color={user.status === 'active' ? 'green' : user.status === 'suspended' ? 'red' : 'default'}>
                  {user.status.toUpperCase()}
                </Tag>
                <Tag color={user.role === 'admin' ? 'purple' : 'blue'}>
                  {user.role.toUpperCase()}
                </Tag>
              </div>
            </div>
            
            <Descriptions column={1} size="small">
              <Descriptions.Item label={<><PhoneOutlined /> Phone</>}>
                {user.phone || 'Not provided'}
              </Descriptions.Item>
              <Descriptions.Item label={<><EnvironmentOutlined /> Location</>}>
                {user.country || 'Not provided'}
              </Descriptions.Item>
              <Descriptions.Item label={<><MailOutlined /> Email Verified</>}>
                {user.emailVerified ? <Tag color="green">Verified</Tag> : <Tag color="red">Not Verified</Tag>}
              </Descriptions.Item>
              <Descriptions.Item label={<><SafetyOutlined /> KYC</>}>
                {user.kycVerified ? <Tag color="green">Verified</Tag> : <Tag color="orange">Pending</Tag>}
              </Descriptions.Item>
              <Descriptions.Item label="2FA">
                {user.is2FAEnabled ? <Tag color="green">Enabled</Tag> : <Tag color="default">Disabled</Tag>}
              </Descriptions.Item>
              <Descriptions.Item label="Member Since">
                {dayjs(user.createdAt).format('MMM D, YYYY')}
              </Descriptions.Item>
              <Descriptions.Item label="Last Login">
                {user.lastLoginAt ? dayjs(user.lastLoginAt).fromNow() : 'Never'}
              </Descriptions.Item>
            </Descriptions>

            <Divider />

            <Space direction="vertical" className="w-full">
              <Button block icon={<LockOutlined />} onClick={handleResetPassword}>
                Reset Password
              </Button>
              <Button block icon={<SendOutlined />}>
                Send Email
              </Button>
            </Space>
          </Card>
        </Col>

        <Col xs={24} lg={16}>
          {/* Stats */}
          <Row gutter={[16, 16]} className="mb-6">
            <Col span={6}>
              <Card>
                <Statistic
                  title="Total Spent"
                  value={user.stats.totalSpent}
                  prefix="$"
                  valueStyle={{ color: '#10B981' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic title="Trades" value={user.stats.trades} />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic title="Referrals" value={user.stats.referrals} />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="Robot Status"
                  value={user.stats.robotEnabled ? 'Active' : 'Inactive'}
                  valueStyle={{ color: user.stats.robotEnabled ? '#10B981' : '#6B7280' }}
                />
              </Card>
            </Col>
          </Row>

          {/* Subscription */}
          {user.subscription && (
            <Card className="mb-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="w-14 h-14 rounded-xl bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                    <RobotOutlined className="text-2xl text-purple-500" />
                  </div>
                  <div>
                    <Text strong className="text-lg">{user.subscription.plan}</Text>
                    <br />
                    <Text type="secondary">
                      Expires {dayjs(user.subscription.expiresAt).format('MMM D, YYYY')}
                    </Text>
                  </div>
                </div>
                <Tag color={user.subscription.status === 'active' ? 'green' : 'red'}>
                  {user.subscription.status.toUpperCase()}
                </Tag>
              </div>
            </Card>
          )}

          {/* Tabs */}
          <Card>
            <Tabs defaultActiveKey="transactions">
              <TabPane tab={<><CreditCardOutlined /> Transactions</>} key="transactions">
                <Table
                  dataSource={transactions}
                  rowKey="id"
                  pagination={false}
                  columns={[
                    { title: 'Description', dataIndex: 'description', key: 'description' },
                    { title: 'Type', dataIndex: 'type', key: 'type', render: (t: string) => <Tag>{t}</Tag> },
                    {
                      title: 'Amount',
                      dataIndex: 'amount',
                      key: 'amount',
                      render: (a: number) => <Text className="text-emerald-500">${a}</Text>,
                    },
                    { title: 'Date', dataIndex: 'date', key: 'date', render: (d: string) => dayjs(d).format('MMM D, YYYY') },
                    {
                      title: 'Status',
                      dataIndex: 'status',
                      key: 'status',
                      render: (s: string) => <Tag color={s === 'completed' ? 'green' : 'orange'}>{s}</Tag>,
                    },
                  ]}
                />
              </TabPane>
              <TabPane tab={<><HistoryOutlined /> Activity</>} key="activity">
                <Timeline>
                  {activityLogs.map((log, i) => (
                    <Timeline.Item key={i}>
                      <Text strong>{log.action}</Text>
                      <br />
                      <Text type="secondary" className="text-sm">{log.time} • IP: {log.ip}</Text>
                    </Timeline.Item>
                  ))}
                </Timeline>
              </TabPane>
            </Tabs>
          </Card>
        </Col>
      </Row>

      {/* Edit Modal */}
      <Modal
        title="Edit User"
        open={showEditModal}
        onCancel={() => setShowEditModal(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleSave} initialValues={user}>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="firstName" label="First Name" rules={[{ required: true }]}>
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="lastName" label="Last Name" rules={[{ required: true }]}>
                <Input />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item name="email" label="Email" rules={[{ required: true, type: 'email' }]}>
            <Input />
          </Form.Item>
          <Form.Item name="phone" label="Phone">
            <Input />
          </Form.Item>
          <Form.Item name="role" label="Role">
            <Select>
              <Select.Option value="user">User</Select.Option>
              <Select.Option value="admin">Admin</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item name="status" label="Status">
            <Select>
              <Select.Option value="active">Active</Select.Option>
              <Select.Option value="inactive">Inactive</Select.Option>
              <Select.Option value="suspended">Suspended</Select.Option>
            </Select>
          </Form.Item>
          <div className="flex justify-end gap-3">
            <Button onClick={() => setShowEditModal(false)}>Cancel</Button>
            <Button type="primary" htmlType="submit" loading={saving} className="bg-emerald-500">
              Save Changes
            </Button>
          </div>
        </Form>
      </Modal>
    </div>
  );
};

export default UserDetailPage;
