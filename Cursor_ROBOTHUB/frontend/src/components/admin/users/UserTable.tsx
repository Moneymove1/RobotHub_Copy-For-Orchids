import React, { useState } from 'react';
import {
  Table,
  Input,
  Select,
  Button,
  Space,
  Tag,
  DatePicker,
  Row,
  Col,
} from 'antd';
import { SearchOutlined, ReloadOutlined, DownloadOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { User } from '../../../types';

const { Option } = Select;
const { RangePicker } = DatePicker;

interface UserTableProps {
  users: User[];
  loading: boolean;
  onRefresh: () => void;
  onUserClick: (user: User) => void;
  onStatusChange: (userId: string, status: string) => void;
}

const UserTable: React.FC<UserTableProps> = ({
  users,
  loading,
  onRefresh,
  onUserClick,
  onStatusChange,
}) => {
  const [searchText, setSearchText] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [pagination, setPagination] = useState({
    current: 1,
    pageSize: 20,
  });

  const handleExport = () => {
    // TODO: Implement CSV/Excel export
    console.log('Export users');
  };

  const getStatusColor = (status: string): string => {
    const colorMap: Record<string, string> = {
      active: 'green',
      suspended: 'orange',
      banned: 'red',
      deleted: 'default',
    };
    return colorMap[status] || 'default';
  };

  const filteredUsers = users.filter((user) => {
    const matchesSearch =
      !searchText ||
      user.email.toLowerCase().includes(searchText.toLowerCase()) ||
      `${user.first_name} ${user.last_name}`
        .toLowerCase()
        .includes(searchText.toLowerCase());
    const matchesStatus = !statusFilter || user.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const columns: ColumnsType<User> = [
    {
      title: 'Email',
      dataIndex: 'email',
      key: 'email',
      sorter: (a, b) => a.email.localeCompare(b.email),
      render: (email: string, record: User) => (
        <Button
          type="link"
          onClick={() => onUserClick(record)}
          style={{ padding: 0 }}
        >
          {email}
        </Button>
      ),
    },
    {
      title: 'Name',
      key: 'name',
      render: (_, record: User) =>
        `${record.first_name || ''} ${record.last_name || ''}`.trim() || 'N/A',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      filters: [
        { text: 'Active', value: 'active' },
        { text: 'Suspended', value: 'suspended' },
        { text: 'Banned', value: 'banned' },
        { text: 'Deleted', value: 'deleted' },
      ],
      onFilter: (value, record) => record.status === value,
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{status.toUpperCase()}</Tag>
      ),
    },
    {
      title: 'Email Verified',
      dataIndex: 'email_verified',
      key: 'email_verified',
      render: (verified: boolean) => (
        <Tag color={verified ? 'green' : 'orange'}>
          {verified ? 'Verified' : 'Unverified'}
        </Tag>
      ),
    },
    {
      title: '2FA',
      dataIndex: 'two_factor_enabled',
      key: 'two_factor_enabled',
      render: (enabled: boolean) => (
        <Tag color={enabled ? 'blue' : 'default'}>
          {enabled ? 'Enabled' : 'Disabled'}
        </Tag>
      ),
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      sorter: (a, b) =>
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Last Login',
      dataIndex: 'last_login',
      key: 'last_login',
      render: (date: string | undefined) =>
        date ? new Date(date).toLocaleDateString() : 'Never',
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '16px' }}>
        <Col xs={24} sm={12} md={8}>
          <Input
            placeholder="Search by email or name"
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            allowClear
          />
        </Col>
        <Col xs={24} sm={12} md={4}>
          <Select
            placeholder="Filter by status"
            style={{ width: '100%' }}
            allowClear
            value={statusFilter}
            onChange={setStatusFilter}
          >
            <Option value="active">Active</Option>
            <Option value="suspended">Suspended</Option>
            <Option value="banned">Banned</Option>
            <Option value="deleted">Deleted</Option>
          </Select>
        </Col>
        <Col xs={24} sm={24} md={12} style={{ textAlign: 'right' }}>
          <Space>
            <Button icon={<ReloadOutlined />} onClick={onRefresh}>
              Refresh
            </Button>
            <Button
              icon={<DownloadOutlined />}
              onClick={handleExport}
            >
              Export
            </Button>
          </Space>
        </Col>
      </Row>

      <Table
        columns={columns}
        dataSource={filteredUsers}
        loading={loading}
        rowKey="id"
        pagination={{
          current: pagination.current,
          pageSize: pagination.pageSize,
          total: filteredUsers.length,
          showSizeChanger: true,
          showTotal: (total) => `Total ${total} users`,
          onChange: (page, pageSize) => {
            setPagination({ current: page, pageSize });
          },
        }}
        scroll={{ x: 'max-content' }}
      />
    </div>
  );
};

export default UserTable;

