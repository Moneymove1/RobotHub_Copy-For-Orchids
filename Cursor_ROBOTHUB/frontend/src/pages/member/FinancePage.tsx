/**
 * Member Finance Page
 * Invoices, subscription management, and payment methods
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  Card,
  Table,
  Button,
  Tag,
  Space,
  Typography,
  Tabs,
  Row,
  Col,
  List,
  Modal,
  Descriptions,
  Alert,
  Empty,
  message,
  Popconfirm,
  Progress,
  Divider,
  Badge,
} from 'antd';
import {
  DollarOutlined,
  CreditCardOutlined,
  FileTextOutlined,
  DownloadOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloseCircleOutlined,
  HistoryOutlined,
  CalendarOutlined,
  RocketOutlined,
  ThunderboltOutlined,
  CrownOutlined,
  ReloadOutlined,
  PlusOutlined,
  DeleteOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;

interface Invoice {
  id: string;
  status: 'paid' | 'pending' | 'failed' | 'refunded';
  total_cents: number;
  currency: string;
  issued_at: string;
  paid_at: string | null;
  pdf_url: string | null;
  items: { description: string; amount_cents: number }[];
}

interface Subscription {
  id: string;
  plan_name: string;
  product_type: 'signals' | 'robot' | 'vip';
  status: 'active' | 'canceled' | 'past_due' | 'trialing';
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  amount_cents: number;
  interval: 'month' | 'year';
}

interface PaymentMethod {
  id: string;
  type: 'card' | 'paypal';
  card_brand?: string;
  card_last4?: string;
  card_exp_month?: number;
  card_exp_year?: number;
  is_default: boolean;
}

interface PaymentHistory {
  id: string;
  amount_cents: number;
  status: 'succeeded' | 'pending' | 'failed';
  created_at: string;
  description: string;
}

export const FinancePage: React.FC = () => {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [paymentMethods, setPaymentMethods] = useState<PaymentMethod[]>([]);
  const [paymentHistory, setPaymentHistory] = useState<PaymentHistory[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [showCancelModal, setShowCancelModal] = useState(false);
  const [selectedInvoice, setSelectedInvoice] = useState<Invoice | null>(null);

  // Load finance data
  const loadFinanceData = useCallback(async () => {
    try {
      setLoading(true);

      const [invoicesData, subscriptionData] = await Promise.all([
        (apiService as any).getInvoices?.(),
        (apiService as any).getSubscription?.(),
      ]);

      setInvoices(invoicesData || generateMockInvoices());
      setSubscription(subscriptionData || generateMockSubscription());
      setPaymentMethods(generateMockPaymentMethods());
      setPaymentHistory(generateMockPaymentHistory());
    } catch (error) {
      console.error('Failed to load finance data:', error);
      // Use mock data
      setInvoices(generateMockInvoices());
      setSubscription(generateMockSubscription());
      setPaymentMethods(generateMockPaymentMethods());
      setPaymentHistory(generateMockPaymentHistory());
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFinanceData();
  }, [loadFinanceData]);

  // Download invoice
  const handleDownloadInvoice = async (invoiceId: string) => {
    try {
      const blob = await (apiService as any).downloadInvoice?.(invoiceId);
      if (blob) {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `invoice-${invoiceId}.pdf`;
        a.click();
      } else {
        message.info('Download simulation: Invoice downloaded');
      }
    } catch (error) {
      message.error('Failed to download invoice');
    }
  };

  // Cancel subscription
  const handleCancelSubscription = async () => {
    try {
      await (apiService as any).cancelSubscription?.();
      message.success('Subscription cancellation scheduled');
      setShowCancelModal(false);
      loadFinanceData();
    } catch (error) {
      // Simulate success for mock
      message.success('Subscription cancellation scheduled (Mock)');
      setShowCancelModal(false);
    }
  };

  const formatCurrency = (cents: number) => {
    return `$${(cents / 100).toFixed(2)}`;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString();
  };

  const getStatusTag = (status: string) => {
    const config: Record<string, { color: string; icon: React.ReactNode }> = {
      paid: { color: 'success', icon: <CheckCircleOutlined /> },
      succeeded: { color: 'success', icon: <CheckCircleOutlined /> },
      active: { color: 'success', icon: <CheckCircleOutlined /> },
      pending: { color: 'warning', icon: <ClockCircleOutlined /> },
      trialing: { color: 'processing', icon: <ClockCircleOutlined /> },
      failed: { color: 'error', icon: <CloseCircleOutlined /> },
      canceled: { color: 'default', icon: <CloseCircleOutlined /> },
      past_due: { color: 'error', icon: <WarningOutlined /> },
      refunded: { color: 'purple', icon: <HistoryOutlined /> },
    };
    const { color, icon } = config[status] || { color: 'default', icon: null };
    return <Tag color={color} icon={icon} className="uppercase">{status}</Tag>;
  };

  const getProductIcon = (type: string) => {
    switch (type) {
      case 'signals': return <ThunderboltOutlined className="text-amber-400" />;
      case 'robot': return <RocketOutlined className="text-emerald-400" />;
      case 'vip': return <CrownOutlined className="text-purple-400" />;
      default: return <DollarOutlined className="text-blue-400" />;
    }
  };

  const invoiceColumns = [
    {
      title: 'Invoice',
      dataIndex: 'id',
      key: 'id',
      render: (id: string) => <Text code className="!text-slate-300">#{id.slice(0, 8)}</Text>,
    },
    {
      title: 'Date',
      dataIndex: 'issued_at',
      key: 'issued_at',
      render: (date: string) => <Text className="text-slate-300">{formatDate(date)}</Text>,
    },
    {
      title: 'Amount',
      dataIndex: 'total_cents',
      key: 'total_cents',
      render: (cents: number) => <Text className="text-white font-medium">{formatCurrency(cents)}</Text>,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusTag(status),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: unknown, record: Invoice) => (
        <Space>
          <Button
            type="text"
            icon={<FileTextOutlined className="text-blue-400" />}
            onClick={() => setSelectedInvoice(record)}
            className="text-blue-400 hover:text-blue-300 hover:bg-blue-500/10"
          >
            View
          </Button>
          <Button
            type="text"
            icon={<DownloadOutlined className="text-slate-400" />}
            onClick={() => handleDownloadInvoice(record.id)}
            className="text-slate-400 hover:text-white hover:bg-slate-700"
          >
            PDF
          </Button>
        </Space>
      ),
    },
  ];

  const daysUntilRenewal = subscription
    ? Math.ceil((new Date(subscription.current_period_end).getTime() - Date.now()) / 86400000)
    : 0;

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <DollarOutlined className="mr-3 text-emerald-400" />
            Billing & Finance
          </Title>
          <Text className="text-slate-400">
            Manage your subscription, invoices, and payment methods
          </Text>
        </div>
        <Button
          icon={<ReloadOutlined />}
          onClick={loadFinanceData}
          className="!bg-slate-800 !border-slate-700 !text-slate-300 hover:!text-white hover:!border-emerald-500"
        >
          Refresh
        </Button>
      </div>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        type="card"
        className="custom-tabs"
        items={[
          {
            key: 'overview',
            label: (
              <span className="flex items-center gap-2 px-2">
                <DollarOutlined /> Overview
              </span>
            ),
            children: (
              <>
                <Row gutter={[24, 24]} className="mb-6">
                  {/* Subscription Card */}
                  <Col span={24} lg={16}>
                    <Card
                      className="glass-card h-full !border-slate-800"
                      title={
                        <Space>
                          {subscription && getProductIcon(subscription.product_type)}
                          <span className="text-white">Current Subscription</span>
                        </Space>
                      }
                      extra={
                        subscription?.status === 'active' && !subscription.cancel_at_period_end && (
                          <Button danger size="small" onClick={() => setShowCancelModal(true)} className="!bg-red-500/10 !border-red-500/20 hover:!bg-red-500/20">
                            Cancel
                          </Button>
                        )
                      }
                      loading={loading}
                    >
                      {subscription ? (
                        <div>
                          <Row gutter={[24, 24]}>
                            <Col xs={24} md={8}>
                              <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/50 flex flex-col items-center justify-center text-center h-full">
                                <Text className="text-slate-400 text-xs uppercase mb-2">Current Plan</Text>
                                <div className="text-3xl mb-1">{getProductIcon(subscription.product_type)}</div>
                                <Text className="text-white font-bold text-lg">{subscription.plan_name}</Text>
                              </div>
                            </Col>
                            <Col xs={24} md={8}>
                              <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/50 flex flex-col items-center justify-center text-center h-full">
                                <Text className="text-slate-400 text-xs uppercase mb-2">Cost</Text>
                                <div className="text-2xl text-white font-bold mb-1">${subscription.amount_cents / 100}</div>
                                <Tag className="!mt-1 !mr-0 !bg-slate-700 !border-slate-600 text-slate-300">/{subscription.interval}</Tag>
                              </div>
                            </Col>
                            <Col xs={24} md={8}>
                              <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/50 flex flex-col items-center justify-center text-center h-full">
                                <Text className="text-slate-400 text-xs uppercase mb-2">Status</Text>
                                <div className="scale-125 mb-1">{getStatusTag(subscription.status)}</div>
                              </div>
                            </Col>
                          </Row>

                          <Divider className="!border-slate-800 my-6" />

                          <Row gutter={[24, 24]}>
                            <Col xs={24} md={12}>
                              <Text className="text-slate-400 block mb-2">Current Period</Text>
                              <div className="flex items-center gap-2 text-white bg-slate-800/30 p-3 rounded-lg border border-slate-700/30">
                                <CalendarOutlined className="text-emerald-400" />
                                <span>{formatDate(subscription.current_period_start)}</span>
                                <span className="text-slate-500">→</span>
                                <span>{formatDate(subscription.current_period_end)}</span>
                              </div>
                            </Col>
                            <Col xs={24} md={12}>
                              <div className="flex items-center justify-between mb-2">
                                <Text className="text-slate-400">
                                  {subscription.cancel_at_period_end ? 'Cancels in' : 'Renews in'}
                                </Text>
                                <Text strong className="text-emerald-400">{daysUntilRenewal} days</Text>
                              </div>
                              <Progress
                                percent={Math.max(0, 100 - (daysUntilRenewal / 30) * 100)}
                                strokeColor="#10b981"
                                trailColor="rgba(255,255,255,0.1)"
                                showInfo={false}
                                className="!mb-0"
                              />
                            </Col>
                          </Row>

                          {subscription.cancel_at_period_end && (
                            <Alert
                              type="warning"
                              message={<span className="font-bold">Subscription Canceled</span>}
                              description={<span className="text-slate-300">Your subscription will end on {formatDate(subscription.current_period_end)}. You'll continue to have access until then.</span>}
                              className="mt-6 !bg-amber-500/10 !border-amber-500/20 text-amber-200"
                              showIcon
                              action={
                                <Button size="small" type="primary" className="!bg-amber-500 !border-amber-500 text-black">
                                  Resume Subscription
                                </Button>
                              }
                            />
                          )}
                        </div>
                      ) : (
                        <Empty
                          description={<span className="text-slate-400">No active subscription</span>}
                          image={Empty.PRESENTED_IMAGE_SIMPLE}
                        >
                          <Button type="primary" href="/pricing" className="!bg-emerald-500 !border-emerald-500">
                            View Plans
                          </Button>
                        </Empty>
                      )}
                    </Card>
                  </Col>

                  {/* Quick Stats */}
                  <Col span={24} lg={8}>
                    <Card title={<span className="text-white">Spending Summary</span>} loading={loading} className="glass-card h-full !border-slate-800">
                      <div className="flex flex-col gap-6">
                        <div className="p-4 rounded-xl bg-gradient-to-br from-slate-800 to-slate-900 border border-slate-700">
                          <Text className="text-slate-400 text-xs uppercase block mb-1">Total Spent (Lifetime)</Text>
                          <div className="text-3xl font-bold text-white">${(invoices.reduce((sum, inv) => sum + (inv.status === 'paid' ? inv.total_cents : 0), 0) / 100).toFixed(2)}</div>
                        </div>

                        <div className="p-4 rounded-xl bg-gradient-to-br from-slate-800 to-slate-900 border border-slate-700">
                          <Text className="text-slate-400 text-xs uppercase block mb-1">Spent This Year</Text>
                          <div className="text-3xl font-bold text-emerald-400">
                            ${(invoices
                              .filter((inv) => {
                                const year = new Date(inv.issued_at).getFullYear();
                                return year === new Date().getFullYear() && inv.status === 'paid';
                              })
                              .reduce((sum, inv) => sum + inv.total_cents, 0) / 100).toFixed(2)
                            }
                          </div>
                        </div>
                      </div>
                    </Card>
                  </Col>
                </Row>

                {/* Recent Invoices */}
                <Card title={<span className="text-white">Recent Invoices</span>} className="glass-card !border-slate-800 mb-6">
                  <Table
                    dataSource={invoices.slice(0, 5)}
                    columns={invoiceColumns}
                    rowKey="id"
                    loading={loading}
                    pagination={false}
                    className="custom-table"
                  />
                  {invoices.length > 5 && (
                    <div className="text-center mt-4">
                      <Button onClick={() => setActiveTab('invoices')} className="!text-emerald-400 hover:!text-emerald-300">
                        View All Invoices
                      </Button>
                    </div>
                  )}
                </Card>
              </>
            ),
          },
          {
            key: 'invoices',
            label: (
              <span className="flex items-center gap-2 px-2">
                <FileTextOutlined /> Invoices
              </span>
            ),
            children: (
              <Card className="glass-card !border-slate-800">
                <Table
                  dataSource={invoices}
                  columns={invoiceColumns}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, className: "text-white" }}
                  className="custom-table"
                />
              </Card>
            ),
          },
          {
            key: 'payment',
            label: (
              <span className="flex items-center gap-2 px-2">
                <CreditCardOutlined /> Payment Methods
              </span>
            ),
            children: (
              <Row gutter={[24, 24]}>
                <Col span={24} md={12}>
                  <Card
                    title={<span className="text-white">Payment Methods</span>}
                    className="glass-card h-full !border-slate-800"
                    extra={
                      <Button type="primary" icon={<PlusOutlined />} className="!bg-emerald-500 !border-emerald-500">
                        Add Card
                      </Button>
                    }
                  >
                    {paymentMethods.length > 0 ? (
                      <List
                        dataSource={paymentMethods}
                        renderItem={(method) => (
                          <List.Item
                            actions={[
                              !method.is_default && (
                                <Button type="link" size="small" className="text-blue-400">
                                  Set Default
                                </Button>
                              ),
                              <Popconfirm title="Remove this card?">
                                <Button type="text" danger size="small" icon={<DeleteOutlined />} />
                              </Popconfirm>,
                            ]}
                            className="!border-slate-700/50 hover:bg-slate-800/30 transition-colors rounded-lg px-2"
                          >
                            <List.Item.Meta
                              avatar={
                                <div className="w-10 h-8 bg-slate-700 rounded flex items-center justify-center text-white">
                                  <CreditCardOutlined style={{ fontSize: 18 }} />
                                </div>
                              }
                              title={
                                <Space>
                                  <Text className="text-white">{method.card_brand?.toUpperCase()} •••• {method.card_last4}</Text>
                                  {method.is_default && <Tag color="blue" className="!m-0">Default</Tag>}
                                </Space>
                              }
                              description={<Text className="text-slate-400">Expires {method.card_exp_month}/{method.card_exp_year}</Text>}
                            />
                          </List.Item>
                        )}
                        className="!border-0"
                      />
                    ) : (
                      <Empty description={<span className="text-slate-400">No payment methods</span>} />
                    )}
                  </Card>
                </Col>

                <Col span={24} md={12}>
                  <Card title={<span className="text-white">Payment History</span>} className="glass-card h-full !border-slate-800">
                    <List
                      dataSource={paymentHistory.slice(0, 5)}
                      renderItem={(payment) => (
                        <List.Item className="!border-slate-700/50 hover:bg-slate-800/30 transition-colors rounded-lg px-2">
                          <List.Item.Meta
                            avatar={
                              <Badge
                                status={payment.status === 'succeeded' ? 'success' : 'error'}
                              />
                            }
                            title={
                              <div className="flex justify-between w-full">
                                <Space>
                                  <Text strong className="text-white">{formatCurrency(payment.amount_cents)}</Text>
                                  {getStatusTag(payment.status)}
                                </Space>
                              </div>
                            }
                            description={
                              <Space className="text-slate-400 text-xs mt-1">
                                <Text className="text-slate-400">{payment.description}</Text>
                                <span className="text-slate-600">•</span>
                                <Text className="text-slate-400">{formatDate(payment.created_at)}</Text>
                              </Space>
                            }
                          />
                        </List.Item>
                      )}
                      className="!border-0"
                    />
                  </Card>
                </Col>
              </Row>
            ),
          },
        ]}
      />

      {/* Cancel Subscription Modal */}
      <Modal
        open={showCancelModal}
        title={<span className="text-lg font-bold">Cancel Subscription?</span>}
        onCancel={() => setShowCancelModal(false)}
        footer={[
          <Button key="keep" onClick={() => setShowCancelModal(false)} className="!border-slate-600 !text-slate-300 hover:!text-white hover:!border-slate-500">
            Keep Subscription
          </Button>,
          <Button key="cancel" danger type="primary" onClick={handleCancelSubscription}>
            Yes, Cancel
          </Button>,
        ]}
        className="glass-modal"
      >
        <Alert
          type="warning"
          message="Are you sure you want to cancel?"
          description={
            <ul className="mt-2 list-disc pl-4 text-slate-600 dark:text-slate-300">
              <li>You'll lose access to {subscription?.product_type} features</li>
              <li>Cancellation takes effect at the end of your billing period</li>
              <li>You can resubscribe anytime</li>
            </ul>
          }
          showIcon
          className="!bg-amber-500/10 !border-amber-500/20"
        />
      </Modal>

      {/* Invoice Detail Modal */}
      <Modal
        open={!!selectedInvoice}
        title={<span className="text-lg font-bold">Invoice #{selectedInvoice?.id.slice(0, 8)}</span>}
        onCancel={() => setSelectedInvoice(null)}
        footer={[
          <Button key="close" onClick={() => setSelectedInvoice(null)} className="!border-slate-600 !text-slate-300 hover:!text-white hover:!border-slate-500">
            Close
          </Button>,
          <Button
            key="download"
            type="primary"
            icon={<DownloadOutlined />}
            onClick={() => selectedInvoice && handleDownloadInvoice(selectedInvoice.id)}
            className="!bg-emerald-500 !border-emerald-500"
          >
            Download PDF
          </Button>,
        ]}
        width={600}
        className="glass-modal"
      >
        {selectedInvoice && (
          <div>
            <Descriptions bordered size="small" column={2} className="custom-descriptions">
              <Descriptions.Item label="Invoice ID"><Text code>{selectedInvoice.id}</Text></Descriptions.Item>
              <Descriptions.Item label="Status">{getStatusTag(selectedInvoice.status)}</Descriptions.Item>
              <Descriptions.Item label="Issued">{formatDate(selectedInvoice.issued_at)}</Descriptions.Item>
              <Descriptions.Item label="Paid">{selectedInvoice.paid_at ? formatDate(selectedInvoice.paid_at) : '-'}</Descriptions.Item>
            </Descriptions>

            <Divider className="!border-slate-200 dark:!border-slate-700">Items</Divider>

            <List
              dataSource={selectedInvoice.items}
              renderItem={(item) => (
                <List.Item className="!border-slate-200 dark:!border-slate-700">
                  <div className="flex justify-between w-full">
                    <Text className="text-slate-700 dark:text-slate-300">{item.description}</Text>
                    <Text strong className="text-slate-900 dark:text-white">{formatCurrency(item.amount_cents)}</Text>
                  </div>
                </List.Item>
              )}
            />

            <Divider className="!border-slate-200 dark:!border-slate-700" />

            <div className="text-right">
              <Text strong className="text-lg text-slate-900 dark:text-white">
                Total: {formatCurrency(selectedInvoice.total_cents)}
              </Text>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

// Mock data generators
function generateMockInvoices(): Invoice[] {
  return [
    {
      id: 'inv-001-abc',
      status: 'paid',
      total_cents: 15000,
      currency: 'USD',
      issued_at: new Date(Date.now() - 30 * 86400000).toISOString(),
      paid_at: new Date(Date.now() - 30 * 86400000).toISOString(),
      pdf_url: null,
      items: [{ description: 'Monthly Signals Subscription', amount_cents: 15000 }],
    },
    {
      id: 'inv-002-def',
      status: 'paid',
      total_cents: 800000,
      currency: 'USD',
      issued_at: new Date(Date.now() - 60 * 86400000).toISOString(),
      paid_at: new Date(Date.now() - 60 * 86400000).toISOString(),
      pdf_url: null,
      items: [{ description: 'RSI Trading Robot', amount_cents: 800000 }],
    },
    {
      id: 'inv-003-ghi',
      status: 'pending',
      total_cents: 15000,
      currency: 'USD',
      issued_at: new Date().toISOString(),
      paid_at: null,
      pdf_url: null,
      items: [{ description: 'Monthly Signals Subscription', amount_cents: 15000 }],
    },
  ];
}

function generateMockSubscription(): Subscription {
  return {
    id: 'sub-001',
    plan_name: 'Signals Pro',
    product_type: 'signals',
    status: 'active',
    current_period_start: new Date(Date.now() - 15 * 86400000).toISOString(),
    current_period_end: new Date(Date.now() + 15 * 86400000).toISOString(),
    cancel_at_period_end: false,
    amount_cents: 15000,
    interval: 'month',
  };
}

function generateMockPaymentMethods(): PaymentMethod[] {
  return [
    {
      id: 'pm-001',
      type: 'card',
      card_brand: 'Visa',
      card_last4: '4242',
      card_exp_month: 12,
      card_exp_year: 2026,
      is_default: true,
    },
  ];
}

function generateMockPaymentHistory(): PaymentHistory[] {
  return [
    {
      id: 'pay-001',
      amount_cents: 15000,
      status: 'succeeded',
      created_at: new Date(Date.now() - 30 * 86400000).toISOString(),
      description: 'Signals Pro - Monthly',
    },
    {
      id: 'pay-002',
      amount_cents: 800000,
      status: 'succeeded',
      created_at: new Date(Date.now() - 60 * 86400000).toISOString(),
      description: 'RSI Trading Robot',
    },
  ];
}

export default FinancePage;

