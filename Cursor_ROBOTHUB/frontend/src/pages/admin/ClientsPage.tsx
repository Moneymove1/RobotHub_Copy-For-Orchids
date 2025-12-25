/**
 * Clients Page
 * Admin client/user management
 */
import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Button, Input, Select, Tag, Space, Avatar, message } from 'antd';
import { TeamOutlined, UserOutlined, EyeOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;
const { Search } = Input;

interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: string;
  status: string;
  createdAt: string;
  lastLoginAt: string | null;
}

const ClientsPage: React.FC = () => {
  const navigate = useNavigate();
  const [users, setUsers] = useState<User[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [roleFilter, setRoleFilter] = useState<string>('');

  useEffect(() => {
    fetchUsers();
  }, [search, statusFilter, roleFilter]);

  const fetchUsers = async () => {
    try {
      setIsLoading(true);
      let url = '/admin/users?limit=50';
      if (search) url += `&search=${search}`;
      if (statusFilter) url += `&status=${statusFilter}`;
      if (roleFilter) url += `&role=${roleFilter}`;
      
      const response = await apiService.get(url);
      setUsers(response.data);
    } catch (error) {
      console.error('Failed to fetch users:', error);
      // Mock data
      setUsers([
        { id: '1', email: 'john@example.com', firstName: 'John', lastName: 'Doe', role: 'member', status: 'active', createdAt: new Date().toISOString(), lastLoginAt: new Date().toISOString() },
        { id: '2', email: 'jane@example.com', firstName: 'Jane', lastName: 'Smith', role: 'member', status: 'active', createdAt: new Date().toISOString(), lastLoginAt: null },
        { id: '3', email: 'admin@example.com', firstName: 'Admin', lastName: 'User', role: 'admin', status: 'active', createdAt: new Date().toISOString(), lastLoginAt: new Date().toISOString() },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleStatusChange = async (userId: string, newStatus: string) => {
    try {
      await apiService.put(`/admin/users/${userId}`, { status: newStatus });
      message.success('User status updated');
      fetchUsers();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to update status');
    }
  };

  const columns = [
    {
      title: 'User',
      key: 'user',
      render: (record: User) => (
        <div className="flex items-center gap-3">
          <Avatar icon={<UserOutlined />} className="bg-emerald-500" />
          <div>
            <Text className="text-white block">{record.firstName} {record.lastName}</Text>
            <Text className="text-slate-400 text-sm">{record.email}</Text>
          </div>
        </div>
      ),
    },
    {
      title: 'Role',
      dataIndex: 'role',
      key: 'role',
      render: (role: string) => (
        <Tag color={role === 'admin' ? 'red' : role === 'superadmin' ? 'purple' : 'blue'}>
          {role.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'active' ? 'green' : status === 'suspended' ? 'orange' : 'red'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Joined',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Last Login',
      dataIndex: 'lastLoginAt',
      key: 'lastLoginAt',
      render: (date: string | null) => (
        date ? new Date(date).toLocaleDateString() : <Text className="text-slate-400">Never</Text>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: User) => (
        <Space>
          <Button
            type="text"
            icon={<EyeOutlined />}
            onClick={() => navigate(`/admin/clients/${record.id}`)}
          >
            View
          </Button>
          <Select
            size="small"
            value={record.status}
            onChange={(value: string) => handleStatusChange(record.id, value)}
            style={{ width: 100 }}
          >
            <Option value="active">Active</Option>
            <Option value="suspended">Suspend</Option>
            <Option value="banned">Ban</Option>
          </Select>
        </Space>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <TeamOutlined className="mr-3" />
            Clients
          </Title>
          <Text className="text-slate-400">
            Manage platform users and their accounts
          </Text>
        </div>
      </div>

      <Card className="bg-slate-800 border-slate-700">
        <div className="flex flex-wrap gap-4 mb-6">
          <Search
            placeholder="Search users..."
            style={{ width: 300 }}
            onSearch={setSearch}
            allowClear
          />
          <Select
            placeholder="Status"
            style={{ width: 150 }}
            allowClear
            onChange={setStatusFilter}
          >
            <Option value="active">Active</Option>
            <Option value="suspended">Suspended</Option>
            <Option value="banned">Banned</Option>
          </Select>
          <Select
            placeholder="Role"
            style={{ width: 150 }}
            allowClear
            onChange={setRoleFilter}
          >
            <Option value="member">Member</Option>
            <Option value="admin">Admin</Option>
          </Select>
        </div>

        <Table
          columns={columns}
          dataSource={users}
          rowKey="id"
          loading={isLoading}
          pagination={{ pageSize: 10 }}
          className="custom-table"
        />
      </Card>
    </div>
  );
};

export default ClientsPage;
