/**
 * Finance Page
 * Admin finance and revenue overview
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Statistic, Table, Tag, Select, DatePicker, Button, Space } from 'antd';
import {
  DollarOutlined,
  ExportOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;
const { RangePicker } = DatePicker;

interface FinanceStats {
  totalRevenue: number;
  monthRevenue: number;
  todayRevenue: number;
  refunds: number;
  activeSubscriptions: number;
  mrr: number;
}

interface Transaction {
  id: string;
  user: string;
  email: string;
  amount: number;
  product: string;
  status: string;
  type: string;
  createdAt: string;
}

const FinancePage: React.FC = () => {
  const [stats, setStats] = useState<FinanceStats | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [typeFilter, setTypeFilter] = useState<string>('');

  useEffect(() => {
    fetchData();
  }, [typeFilter]);

  const fetchData = async () => {
    try {
      setIsLoading(true);
      let url = '/admin/finance/transactions';
      if (typeFilter) url += `?type=${typeFilter}`;
      
      const [statsRes, transactionsRes] = await Promise.all([
        apiService.get('/admin/finance/stats'),
        apiService.get(url),
      ]);
      
      setStats(statsRes.data);
      setTransactions(transactionsRes.data);
    } catch (error) {
      console.error('Failed to fetch finance data:', error);
      // Mock data
      setStats({
        totalRevenue: 245000,
        monthRevenue: 28500,
        todayRevenue: 2450,
        refunds: 1250,
        activeSubscriptions: 342,
        mrr: 51300,
      });
      setTransactions([
        { id: '1', user: 'John Doe', email: 'john@example.com', amount: 150, product: 'Signals Monthly', status: 'completed', type: 'subscription', createdAt: new Date().toISOString() },
        { id: '2', user: 'Jane Smith', email: 'jane@example.com', amount: 8000, product: 'Robot License', status: 'completed', type: 'one-time', createdAt: new Date().toISOString() },
        { id: '3', user: 'Bob Wilson', email: 'bob@example.com', amount: -150, product: 'Refund', status: 'refunded', type: 'refund', createdAt: new Date().toISOString() },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const columns = [
    {
      title: 'Transaction',
      key: 'transaction',
      render: (record: Transaction) => (
        <div>
          <Text className="text-white block">{record.user}</Text>
          <Text className="text-slate-400 text-sm">{record.email}</Text>
        </div>
      ),
    },
    {
      title: 'Product',
      dataIndex: 'product',
      key: 'product',
      render: (product: string) => <Text className="text-white">{product}</Text>,
    },
    {
      title: 'Amount',
      dataIndex: 'amount',
      key: 'amount',
      render: (amount: number) => (
        <Text className={amount >= 0 ? 'text-emerald-400' : 'text-red-400'}>
          {amount >= 0 ? '+' : ''}${Math.abs(amount).toFixed(2)}
        </Text>
      ),
    },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => (
        <Tag color={type === 'subscription' ? 'blue' : type === 'one-time' ? 'green' : 'red'}>
          {type.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'completed' ? 'green' : status === 'pending' ? 'orange' : 'red'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Date',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => new Date(date).toLocaleString(),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <DollarOutlined className="mr-3" />
            Finance
          </Title>
          <Text className="text-slate-400">
            Revenue and transaction management
          </Text>
        </div>
        <Button icon={<ExportOutlined />}>Export Report</Button>
      </div>

      {/* Stats */}
      <Row gutter={[16, 16]}>
        <Col xs={12} sm={8} lg={4}>
          <Card className="bg-gradient-to-br from-emerald-500/20 to-emerald-600/10 border-emerald-500/30">
            <Statistic
              title={<Text className="text-emerald-300">Total Revenue</Text>}
              value={stats?.totalRevenue || 0}
              prefix="$"
              valueStyle={{ color: '#10b981' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">This Month</Text>}
              value={stats?.monthRevenue || 0}
              prefix="$"
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Today</Text>}
              value={stats?.todayRevenue || 0}
              prefix="$"
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">MRR</Text>}
              value={stats?.mrr || 0}
              prefix="$"
              valueStyle={{ color: '#3b82f6' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Subscriptions</Text>}
              value={stats?.activeSubscriptions || 0}
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={8} lg={4}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Refunds</Text>}
              value={stats?.refunds || 0}
              prefix="$"
              valueStyle={{ color: '#ef4444' }}
            />
          </Card>
        </Col>
      </Row>

      {/* Transactions */}
      <Card className="bg-slate-800 border-slate-700">
        <div className="flex items-center justify-between mb-6">
          <Title level={4} className="!text-white !mb-0">Recent Transactions</Title>
          <Space>
            <RangePicker />
            <Select
              placeholder="Filter by type"
              style={{ width: 150 }}
              allowClear
              onChange={setTypeFilter}
            >
              <Option value="subscription">Subscription</Option>
              <Option value="one-time">One-time</Option>
              <Option value="refund">Refund</Option>
            </Select>
          </Space>
        </div>

        <Table
          columns={columns}
          dataSource={transactions}
          rowKey="id"
          loading={isLoading}
          pagination={{ pageSize: 10 }}
          className="custom-table"
        />
      </Card>
    </div>
  );
};

export default FinancePage;
