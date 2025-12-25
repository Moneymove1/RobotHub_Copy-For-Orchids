import React, { useState } from 'react';
import { Table, Input, Select, Button, Space, Tag, Row, Col } from 'antd';
import { SearchOutlined, ReloadOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { Subscription } from '../../../types';

const { Option } = Select;

interface SubscriptionTableProps {
  subscriptions: Subscription[];
  loading: boolean;
  onRefresh: () => void;
}

const SubscriptionTable: React.FC<SubscriptionTableProps> = ({
  subscriptions,
  loading,
  onRefresh,
}) => {
  const [searchText, setSearchText] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [typeFilter, setTypeFilter] = useState<string | undefined>();

  const getStatusColor = (status: string): string => {
    const colorMap: Record<string, string> = {
      active: 'green',
      canceled: 'orange',
      past_due: 'red',
      unpaid: 'red',
      trialing: 'blue',
      incomplete: 'default',
    };
    return colorMap[status] || 'default';
  };

  const filteredSubscriptions = subscriptions.filter((sub) => {
    const matchesSearch = !searchText || sub.id.includes(searchText);
    const matchesStatus = !statusFilter || sub.status === statusFilter;
    const matchesType = !typeFilter || sub.product_type === typeFilter;
    return matchesSearch && matchesStatus && matchesType;
  });

  const columns: ColumnsType<Subscription> = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: 'User ID',
      dataIndex: 'user_id',
      key: 'user_id',
    },
    {
      title: 'Product Type',
      dataIndex: 'product_type',
      key: 'product_type',
      render: (type: string) => <Tag>{type}</Tag>,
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
      title: 'Period Start',
      dataIndex: 'current_period_start',
      key: 'current_period_start',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Period End',
      dataIndex: 'current_period_end',
      key: 'current_period_end',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '16px' }}>
        <Col xs={24} sm={12} md={8}>
          <Input
            placeholder="Search by ID"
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
            <Option value="canceled">Canceled</Option>
            <Option value="past_due">Past Due</Option>
            <Option value="unpaid">Unpaid</Option>
            <Option value="trialing">Trialing</Option>
          </Select>
        </Col>
        <Col xs={24} sm={12} md={4}>
          <Select
            placeholder="Filter by type"
            style={{ width: '100%' }}
            allowClear
            value={typeFilter}
            onChange={setTypeFilter}
          >
            <Option value="robot">Robot</Option>
            <Option value="signals">Signals</Option>
            <Option value="bundle">Bundle</Option>
          </Select>
        </Col>
        <Col xs={24} sm={24} md={8} style={{ textAlign: 'right' }}>
          <Button icon={<ReloadOutlined />} onClick={onRefresh}>
            Refresh
          </Button>
        </Col>
      </Row>

      <Table
        columns={columns}
        dataSource={filteredSubscriptions}
        loading={loading}
        rowKey="id"
        pagination={{
          showSizeChanger: true,
          showTotal: (total) => `Total ${total} subscriptions`,
        }}
      />
    </div>
  );
};

export default SubscriptionTable;

