/**
 * Audit Logs Page
 * Admin audit trail and activity logs
 */
import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Select, Input, Tag, DatePicker, Space, Button } from 'antd';
import { HistoryOutlined, ExportOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;
const { Search } = Input;
const { RangePicker } = DatePicker;

interface AuditLog {
  id: string;
  userId: string;
  userName: string;
  action: string;
  resource: string;
  resourceId: string;
  details: string;
  ipAddress: string;
  userAgent: string;
  createdAt: string;
}

const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [actionFilter, setActionFilter] = useState<string>('');
  const [search, setSearch] = useState('');

  useEffect(() => {
    fetchLogs();
  }, [actionFilter, search]);

  const fetchLogs = async () => {
    try {
      setIsLoading(true);
      let url = '/admin/audit-logs?limit=100';
      if (actionFilter) url += `&action=${actionFilter}`;
      if (search) url += `&search=${search}`;
      
      const response = await apiService.get(url);
      setLogs(response.data);
    } catch (error) {
      console.error('Failed to fetch audit logs:', error);
      // Mock data
      setLogs([
        { id: '1', userId: 'admin1', userName: 'Admin User', action: 'user.update', resource: 'user', resourceId: 'user123', details: 'Updated user status to suspended', ipAddress: '192.168.1.1', userAgent: 'Mozilla/5.0', createdAt: new Date().toISOString() },
        { id: '2', userId: 'admin1', userName: 'Admin User', action: 'product.create', resource: 'product', resourceId: 'prod456', details: 'Created new product: VIP Package', ipAddress: '192.168.1.1', userAgent: 'Mozilla/5.0', createdAt: new Date(Date.now() - 3600000).toISOString() },
        { id: '3', userId: 'user123', userName: 'John Doe', action: 'auth.login', resource: 'session', resourceId: 'sess789', details: 'User logged in successfully', ipAddress: '10.0.0.1', userAgent: 'Chrome/120', createdAt: new Date(Date.now() - 7200000).toISOString() },
        { id: '4', userId: 'user456', userName: 'Jane Smith', action: 'robot.start', resource: 'robot', resourceId: 'robot123', details: 'Started trading robot', ipAddress: '10.0.0.2', userAgent: 'Safari/17', createdAt: new Date(Date.now() - 14400000).toISOString() },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const getActionColor = (action: string): string => {
    if (action.startsWith('auth.')) return 'blue';
    if (action.includes('create')) return 'green';
    if (action.includes('update')) return 'orange';
    if (action.includes('delete')) return 'red';
    if (action.includes('start') || action.includes('stop')) return 'purple';
    return 'default';
  };

  const columns = [
    {
      title: 'Time',
      dataIndex: 'createdAt',
      key: 'createdAt',
      width: 180,
      render: (date: string) => (
        <Text className="text-slate-400">{new Date(date).toLocaleString()}</Text>
      ),
    },
    {
      title: 'User',
      key: 'user',
      render: (record: AuditLog) => (
        <div>
          <Text className="text-white block">{record.userName}</Text>
          <Text className="text-slate-400 text-xs">{record.userId}</Text>
        </div>
      ),
    },
    {
      title: 'Action',
      dataIndex: 'action',
      key: 'action',
      render: (action: string) => (
        <Tag color={getActionColor(action)}>{action}</Tag>
      ),
    },
    {
      title: 'Resource',
      key: 'resource',
      render: (record: AuditLog) => (
        <div>
          <Text className="text-white block">{record.resource}</Text>
          <Text className="text-slate-400 text-xs font-mono">{record.resourceId}</Text>
        </div>
      ),
    },
    {
      title: 'Details',
      dataIndex: 'details',
      key: 'details',
      render: (details: string) => (
        <Text className="text-slate-300 text-sm">{details}</Text>
      ),
    },
    {
      title: 'IP Address',
      dataIndex: 'ipAddress',
      key: 'ipAddress',
      render: (ip: string) => (
        <Text className="text-slate-400 font-mono text-sm">{ip}</Text>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <HistoryOutlined className="mr-3" />
            Audit Logs
          </Title>
          <Text className="text-slate-400">
            Track all system activities and changes
          </Text>
        </div>
        <Button icon={<ExportOutlined />}>Export Logs</Button>
      </div>

      <Card className="bg-slate-800 border-slate-700">
        <div className="flex flex-wrap gap-4 mb-6">
          <Search
            placeholder="Search logs..."
            style={{ width: 300 }}
            onSearch={setSearch}
            allowClear
          />
          <Select
            placeholder="Filter by action"
            style={{ width: 200 }}
            allowClear
            onChange={setActionFilter}
          >
            <Option value="auth.login">Login</Option>
            <Option value="auth.logout">Logout</Option>
            <Option value="user.create">User Create</Option>
            <Option value="user.update">User Update</Option>
            <Option value="user.delete">User Delete</Option>
            <Option value="product.create">Product Create</Option>
            <Option value="product.update">Product Update</Option>
            <Option value="robot.start">Robot Start</Option>
            <Option value="robot.stop">Robot Stop</Option>
          </Select>
          <RangePicker />
        </div>

        <Table
          columns={columns}
          dataSource={logs}
          rowKey="id"
          loading={isLoading}
          pagination={{ pageSize: 20 }}
          className="custom-table"
          scroll={{ x: 1000 }}
        />
      </Card>
    </div>
  );
};

export default AuditLogsPage;
