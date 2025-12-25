import React, { useState, useEffect } from 'react';
import { Card, Table, Tag, Statistic, Row, Col, Alert } from 'antd';
import { DollarOutlined, WarningOutlined, CheckCircleOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface Payment {
  id: string;
  order_number: string;
  user_email: string;
  amount: number;
  status: string;
  payment_method: string;
  created_at: string;
  failed_reason?: string;
}

const PaymentMonitor: React.FC = () => {
  const [payments, setPayments] = useState<Payment[]>([]);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({
    totalRevenue: 0,
    failedPayments: 0,
    successRate: 0,
  });

  useEffect(() => {
    loadPayments();
  }, []);

  const loadPayments = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/payments');
      const mockPayments: Payment[] = [];
      setPayments(mockPayments);

      // Calculate stats
      const total = mockPayments.reduce((sum, p) => sum + (p.status === 'completed' ? p.amount : 0), 0);
      const failed = mockPayments.filter((p) => p.status === 'failed').length;
      const successRate = mockPayments.length > 0
        ? ((mockPayments.length - failed) / mockPayments.length) * 100
        : 0;

      setStats({
        totalRevenue: total,
        failedPayments: failed,
        successRate,
      });
    } catch (error) {
      console.error('Failed to load payments:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string): string => {
    const colorMap: Record<string, string> = {
      completed: 'green',
      pending: 'orange',
      failed: 'red',
      refunded: 'default',
    };
    return colorMap[status] || 'default';
  };

  const failedPayments = payments.filter((p) => p.status === 'failed');

  const columns: ColumnsType<Payment> = [
    {
      title: 'Order Number',
      dataIndex: 'order_number',
      key: 'order_number',
    },
    {
      title: 'User',
      dataIndex: 'user_email',
      key: 'user_email',
    },
    {
      title: 'Amount',
      dataIndex: 'amount',
      key: 'amount',
      render: (amount: number) => `$${amount.toFixed(2)}`,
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
      title: 'Payment Method',
      dataIndex: 'payment_method',
      key: 'payment_method',
    },
    {
      title: 'Date',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleString(),
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Total Revenue"
              value={stats.totalRevenue}
              prefix={<DollarOutlined />}
              precision={2}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Failed Payments"
              value={stats.failedPayments}
              prefix={<WarningOutlined />}
              valueStyle={{ color: '#cf1322' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Success Rate"
              value={stats.successRate}
              suffix="%"
              prefix={<CheckCircleOutlined />}
              precision={2}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
      </Row>

      {failedPayments.length > 0 && (
        <Alert
          message={`${failedPayments.length} failed payments require attention`}
          type="warning"
          showIcon
          style={{ marginBottom: '16px' }}
        />
      )}

      <Card title="Recent Payments">
        <Table
          columns={columns}
          dataSource={payments}
          loading={loading}
          rowKey="id"
          pagination={{ pageSize: 20 }}
        />
      </Card>
    </div>
  );
};

export default PaymentMonitor;

