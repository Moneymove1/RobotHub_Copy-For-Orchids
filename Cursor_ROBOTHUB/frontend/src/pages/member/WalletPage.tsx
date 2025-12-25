/**
 * Wallet Page
 * Manage funds and payment methods
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Button, Table, Modal, Form, Input, Select, Typography, Tag, Space, Tabs, message } from 'antd';
import { WalletOutlined, CreditCardOutlined, BankOutlined, DollarOutlined, PlusOutlined, ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

interface PaymentMethod {
  id: string;
  type: string;
  last4: string;
  brand?: string;
  expMonth?: number;
  expYear?: number;
  isDefault: boolean;
}

interface Transaction {
  id: string;
  type: string;
  amount: number;
  currency: string;
  status: string;
  description: string;
  createdAt: string;
}

const WalletPage: React.FC = () => {
  const [balance, setBalance] = useState(0);
  const [pendingPayout, setPendingPayout] = useState(0);
  const [paymentMethods, setPaymentMethods] = useState<PaymentMethod[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isAddMethodModalOpen, setIsAddMethodModalOpen] = useState(false);
  const [isWithdrawModalOpen, setIsWithdrawModalOpen] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchWalletData();
  }, []);

  const fetchWalletData = async () => {
    try {
      setIsLoading(true);
      // Fetch wallet data
      const [walletRes, methodsRes, transactionsRes] = await Promise.all([
        apiService.get('/billing/wallet'),
        apiService.get('/billing/payment-methods'),
        apiService.get('/billing/transactions'),
      ]);
      
      setBalance(walletRes.data.balance || 0);
      setPendingPayout(walletRes.data.pendingPayout || 0);
      setPaymentMethods(methodsRes.data || []);
      setTransactions(transactionsRes.data || []);
    } catch (error) {
      console.error('Failed to fetch wallet data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAddPaymentMethod = async (values: any) => {
    try {
      await apiService.post('/billing/payment-methods', values);
      message.success('Payment method added successfully');
      setIsAddMethodModalOpen(false);
      form.resetFields();
      fetchWalletData();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to add payment method');
    }
  };

  const handleWithdraw = async (values: any) => {
    try {
      await apiService.post('/billing/withdraw', values);
      message.success('Withdrawal request submitted');
      setIsWithdrawModalOpen(false);
      form.resetFields();
      fetchWalletData();
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Failed to submit withdrawal');
    }
  };

  const transactionColumns = [
    {
      title: 'Date',
      dataIndex: 'createdAt',
      key: 'createdAt',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => (
        <Tag color={type === 'credit' ? 'green' : 'red'}>
          {type === 'credit' ? <ArrowDownOutlined /> : <ArrowUpOutlined />} {type.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
    },
    {
      title: 'Amount',
      dataIndex: 'amount',
      key: 'amount',
      render: (amount: number, record: Transaction) => (
        <Text className={record.type === 'credit' ? 'text-green-500' : 'text-red-500'}>
          {record.type === 'credit' ? '+' : '-'}${amount.toFixed(2)}
        </Text>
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
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Title level={2} className="!text-white !mb-0">
          <WalletOutlined className="mr-3" />
          Wallet
        </Title>
        <Space>
          <Button icon={<PlusOutlined />} onClick={() => setIsAddMethodModalOpen(true)}>
            Add Payment Method
          </Button>
          <Button type="primary" onClick={() => setIsWithdrawModalOpen(true)} disabled={balance <= 0}>
            Withdraw Funds
          </Button>
        </Space>
      </div>

      {/* Balance Cards */}
      <Row gutter={[24, 24]}>
        <Col xs={24} sm={12} lg={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Available Balance</Text>}
              value={balance}
              precision={2}
              prefix={<DollarOutlined />}
              valueStyle={{ color: '#10b981' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Pending Payout</Text>}
              value={pendingPayout}
              precision={2}
              prefix={<DollarOutlined />}
              valueStyle={{ color: '#f59e0b' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Payment Methods</Text>}
              value={paymentMethods.length}
              prefix={<CreditCardOutlined />}
              valueStyle={{ color: '#6366f1' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Total Transactions</Text>}
              value={transactions.length}
              prefix={<BankOutlined />}
              valueStyle={{ color: '#8b5cf6' }}
            />
          </Card>
        </Col>
      </Row>

      {/* Tabs */}
      <Tabs
        defaultActiveKey="transactions"
        items={[
          {
            key: 'transactions',
            label: 'Transaction History',
            children: (
              <Card className="bg-slate-800 border-slate-700">
                <Table
                  columns={transactionColumns}
                  dataSource={transactions}
                  rowKey="id"
                  loading={isLoading}
                  pagination={{ pageSize: 10 }}
                  className="custom-table"
                />
              </Card>
            ),
          },
          {
            key: 'methods',
            label: 'Payment Methods',
            children: (
              <Row gutter={[16, 16]}>
                {paymentMethods.map((method) => (
                  <Col xs={24} sm={12} lg={8} key={method.id}>
                    <Card
                      className={`bg-slate-800 border-slate-700 ${method.isDefault ? 'border-emerald-500' : ''}`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <CreditCardOutlined className="text-2xl text-emerald-400" />
                          <div>
                            <Text className="text-white block">
                              {method.brand || method.type} •••• {method.last4}
                            </Text>
                            {method.expMonth && (
                              <Text className="text-slate-400 text-sm">
                                Expires {method.expMonth}/{method.expYear}
                              </Text>
                            )}
                          </div>
                        </div>
                        {method.isDefault && <Tag color="green">Default</Tag>}
                      </div>
                    </Card>
                  </Col>
                ))}
                <Col xs={24} sm={12} lg={8}>
                  <Card
                    className="bg-slate-800 border-slate-700 border-dashed cursor-pointer hover:border-emerald-500"
                    onClick={() => setIsAddMethodModalOpen(true)}
                  >
                    <div className="flex items-center justify-center gap-2 py-4">
                      <PlusOutlined className="text-emerald-400" />
                      <Text className="text-slate-400">Add Payment Method</Text>
                    </div>
                  </Card>
                </Col>
              </Row>
            ),
          },
        ]}
      />

      {/* Add Payment Method Modal */}
      <Modal
        title="Add Payment Method"
        open={isAddMethodModalOpen}
        onCancel={() => setIsAddMethodModalOpen(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleAddPaymentMethod}>
          <Form.Item name="type" label="Type" rules={[{ required: true }]}>
            <Select placeholder="Select payment method type">
              <Option value="card">Credit/Debit Card</Option>
              <Option value="bank">Bank Account</Option>
              <Option value="crypto">Crypto Wallet</Option>
            </Select>
          </Form.Item>
          <Form.Item name="cardNumber" label="Card Number" rules={[{ required: true }]}>
            <Input placeholder="1234 5678 9012 3456" />
          </Form.Item>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="expiry" label="Expiry" rules={[{ required: true }]}>
                <Input placeholder="MM/YY" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="cvv" label="CVV" rules={[{ required: true }]}>
                <Input placeholder="123" />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              Add Payment Method
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* Withdraw Modal */}
      <Modal
        title="Withdraw Funds"
        open={isWithdrawModalOpen}
        onCancel={() => setIsWithdrawModalOpen(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleWithdraw}>
          <Form.Item name="amount" label="Amount" rules={[{ required: true }]}>
            <Input type="number" prefix="$" placeholder="0.00" max={balance} />
          </Form.Item>
          <Form.Item name="method" label="Withdraw To" rules={[{ required: true }]}>
            <Select placeholder="Select withdrawal method">
              <Option value="bank">Bank Account</Option>
              <Option value="paypal">PayPal</Option>
              <Option value="crypto">Crypto Wallet</Option>
            </Select>
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              Submit Withdrawal Request
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default WalletPage;

