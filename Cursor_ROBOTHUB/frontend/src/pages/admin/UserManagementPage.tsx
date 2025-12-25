/**
 * User Management Page
 * Admin interface for managing users
 */
import React, { useState } from 'react';
import { Row, Col, Typography, Input, Button, Table, Tag, Space, Avatar, Modal, Form, Select, Checkbox, message, Dropdown, MenuProps } from 'antd';
import {
  UserOutlined,
  SearchOutlined,
  UserAddOutlined,
  MoreOutlined,
  MailOutlined,
  PhoneOutlined,
  GlobalOutlined,
  CheckCircleOutlined,
  StopOutlined,
  DeleteOutlined,
  EditOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import { useAdminUsers } from '../../hooks/useAdminUsers';
import { User } from '../../types';

const { Title, Text } = Typography;
const { Option } = Select;

const UserManagementPage: React.FC = () => {
  const {
    users,
    loading,
    error,
    loadUsers,
    createUser,
    updateUserStatus,
  } = useAdminUsers();

  const [search, setSearch] = useState('');
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [createForm] = Form.useForm();
  const [formLoading, setFormLoading] = useState(false);

  // Initial fetch is handled by hook

  const handleCreateUser = async (values: any) => {
    try {
      setFormLoading(true);
      await createUser(values);
      message.success('User created successfully');
      setIsCreateModalOpen(false);
      createForm.resetFields();
    } catch (err: any) {
      message.error(err.message || 'Failed to create user');
    } finally {
      setFormLoading(false);
    }
  };

  const handleStatusUpdate = async (userId: string, status: string) => {
    try {
      await updateUserStatus(userId, status);
      message.success(`User ${status === 'active' ? 'activated' : 'suspended'}`);
    } catch (err: any) {
      message.error('Failed to update status');
    }
  };

  const columns = [
    {
      title: 'User',
      key: 'user',
      render: (_: any, record: User) => (
        <div className="flex items-center gap-3">
          <Avatar
            src={record.avatar}
            icon={<UserOutlined />}
            className="bg-slate-700"
            size="large"
          />
          <div>
            <Text className="text-white block font-medium">{record.firstName} {record.lastName}</Text>
            <Text className="text-slate-400 text-xs">{record.email}</Text>
          </div>
        </div>
      ),
    },
    {
      title: 'Role',
      dataIndex: 'role',
      key: 'role',
      render: (role: string) => (
        <Tag color={role === 'admin' ? 'purple' : 'blue'} className="capitalize border-0 font-medium">
          {role}
        </Tag>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        let color = 'default';
        if (status === 'active') color = 'success';
        if (status === 'suspended') color = 'error';
        if (status === 'pending_invite') color = 'warning';
        return (
          <Tag color={color} className="capitalize border-0 font-medium">
            {status.replace('_', ' ')}
          </Tag>
        );
      },
    },
    {
      title: 'Joined',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => (
        <Text className="text-slate-400 text-sm">
          {new Date(date).toLocaleDateString()}
        </Text>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: User) => {
        const items: MenuProps['items'] = [
          {
            key: 'edit',
            label: 'Edit Details',
            icon: <EditOutlined />,
          },
          {
            key: 'status',
            label: record.status === 'active' ? 'Suspend User' : 'Activate User',
            icon: record.status === 'active' ? <StopOutlined /> : <CheckCircleOutlined />,
            danger: record.status === 'active',
            onClick: () => handleStatusUpdate(record.id, record.status === 'active' ? 'suspended' : 'active'),
          },
          { type: 'divider' },
          {
            key: 'delete',
            label: 'Delete User',
            icon: <DeleteOutlined />,
            danger: true,
            disabled: true, // Not implemented
          },
        ];

        return (
          <Dropdown menu={{ items }} trigger={['click']} overlayClassName="glass-dropdown">
            <Button type="text" icon={<MoreOutlined className="text-slate-400 text-lg" />} />
          </Dropdown>
        );
      },
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-500/10 border border-blue-500/20">
              <UserOutlined className="text-blue-400" />
            </div>
            User Management
          </Title>
          <Text className="text-slate-400">Manage platform users, roles, and access</Text>
        </div>
        <Button
          type="primary"
          icon={<UserAddOutlined />}
          size="large"
          onClick={() => setIsCreateModalOpen(true)}
          className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg"
        >
          Add New User
        </Button>
      </div>

      <div className="glass-card p-6">
        <div className="mb-6 flex items-center gap-4">
          <Input
            prefix={<SearchOutlined className="text-slate-500" />}
            placeholder="Search users..."
            className="!bg-slate-900 !border-slate-700 !text-white h-10 rounded-lg max-w-md"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {/* Additional filters could go here */}
        </div>

        <Table
          columns={columns}
          dataSource={users.filter(u => u.email.toLowerCase().includes(search.toLowerCase()) || u.firstName.toLowerCase().includes(search.toLowerCase()))}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10, showSizeChanger: true }}
          className="custom-table"
        />
      </div>

      <Modal
        title={<span className="text-white">Create New User</span>}
        open={isCreateModalOpen}
        onCancel={() => setIsCreateModalOpen(false)}
        footer={null}
        className="glass-modal"
        width={600}
      >
        <Form
          form={createForm}
          layout="vertical"
          onFinish={handleCreateUser}
          initialValues={{ role: 'member', sendInvite: true }}
          className="pt-4"
        >
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="firstName" label={<Text className="text-slate-300">First Name</Text>} rules={[{ required: true }]}>
                <Input className="!bg-slate-900 !border-slate-700 !text-white h-10 rounded-lg focus:!border-emerald-500" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="lastName" label={<Text className="text-slate-300">Last Name</Text>} rules={[{ required: true }]}>
                <Input className="!bg-slate-900 !border-slate-700 !text-white h-10 rounded-lg focus:!border-emerald-500" />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item name="email" label={<Text className="text-slate-300">Email Address</Text>} rules={[{ required: true, type: 'email' }]}>
            <Input prefix={<MailOutlined className="text-slate-500" />} className="!bg-slate-900 !border-slate-700 !text-white h-10 rounded-lg focus:!border-emerald-500" />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="role" label={<Text className="text-slate-300">Role</Text>} rules={[{ required: true }]}>
                <Select className="h-10" popupClassName="glass-dropdown">
                  <Option value="member">Member</Option>
                  <Option value="admin">Admin</Option>
                </Select>
              </Form.Item>
            </Col>
            <Col span={12}>
              {/* Placeholder for phone or country if needed */}
            </Col>
          </Row>

          <Form.Item name="sendInvite" valuePropName="checked" className="mb-6">
            <Checkbox className="text-slate-300">Send welcome email with password setup link</Checkbox>
          </Form.Item>

          <div className="flex justify-end gap-3">
            <Button onClick={() => setIsCreateModalOpen(false)} className="!bg-transparent !border-slate-600 !text-slate-300 hover:!text-white hover:!border-slate-500">
              Cancel
            </Button>
            <Button type="primary" htmlType="submit" loading={formLoading} className="!bg-emerald-500 !border-emerald-500 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-lg px-6">
              Create User
            </Button>
          </div>
        </Form>
      </Modal>
    </div>
  );
};

export default UserManagementPage;
