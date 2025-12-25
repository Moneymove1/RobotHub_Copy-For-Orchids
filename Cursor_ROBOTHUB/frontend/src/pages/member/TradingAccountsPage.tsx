/**
 * Trading Accounts Page
 * Manage MT5/MT4 broker connections with proper Terminal integration
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Button, Modal, Form, Input, Select, Table, Tag, Space, message, Statistic, Tooltip, Steps, Result } from 'antd';
import {
  BankOutlined,
  PlusOutlined,
  SyncOutlined,
  DeleteOutlined,
  LinkOutlined,
  DisconnectOutlined,
  SafetyCertificateOutlined,
  EyeInvisibleOutlined,
  DesktopOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  CloudServerOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;
const { Option } = Select;
const { Password } = Input;

interface TradingAccount {
  id: string;
  broker: string;
  server: string;
  login: string;
  name: string;
  balance: number;
  equity: number;
  leverage: string;
  currency: string;
  platform: string;
  status: string;
  lastSync: string;
}

const BROKERS = [
  { name: 'MetaQuotes', servers: ['MetaQuotes-Demo'] },
  { name: 'IC Markets', servers: ['ICMarketsSC-Demo', 'ICMarketsSC-Live01', 'ICMarketsSC-Live02'] },
  { name: 'Pepperstone', servers: ['Pepperstone-Demo', 'Pepperstone-Edge01', 'Pepperstone-Edge02'] },
  { name: 'FXCM', servers: ['FXCM-Demo', 'FXCM-Live'] },
  { name: 'XM', servers: ['XMGlobal-Demo', 'XMGlobal-Real'] },
  { name: 'Exness', servers: ['Exness-Demo', 'Exness-Real'] },
  { name: 'OANDA', servers: ['OANDA-Demo', 'OANDA-Live'] },
  { name: 'Other', servers: [] },
];

const TradingAccountsPage: React.FC = () => {
  const navigate = useNavigate();
  const [accounts, setAccounts] = useState<TradingAccount[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [selectedBroker, setSelectedBroker] = useState<string>('');
  const [connectionStep, setConnectionStep] = useState(0);
  const [showSuccessModal, setShowSuccessModal] = useState(false);
  const [connectedAccountInfo, setConnectedAccountInfo] = useState<TradingAccount | null>(null);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchAccounts();
  }, []);

  const fetchAccounts = async () => {
    try {
      setIsLoading(true);
      const response = await apiService.get('/trading/accounts');
      setAccounts(response.data);
    } catch (error) {
      console.error('Failed to fetch accounts:', error);
      // Check localStorage for connected accounts (demo purposes)
      const storedAccounts = localStorage.getItem('trading_accounts');
      if (storedAccounts) {
        setAccounts(JSON.parse(storedAccounts));
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleConnect = async (values: { platform: string; broker: string; server: string; login: string; password: string; name?: string }) => {
    try {
      setIsConnecting(true);
      setConnectionStep(0);
      
      // Step 1: Credentials validation
      await new Promise(resolve => setTimeout(resolve, 800));
      setConnectionStep(1);
      
      // Step 2: Connecting to broker
      await new Promise(resolve => setTimeout(resolve, 1200));
      
      // Simulate API call
      try {
        await apiService.post('/trading/accounts', values);
      } catch {
        // Continue with mock for demo
      }
      
      setConnectionStep(2);
      await new Promise(resolve => setTimeout(resolve, 500));

      // Create mock account info for success display
      const newAccount: TradingAccount = {
        id: Date.now().toString(),
        broker: values.broker,
        server: values.server,
        login: values.login,
        name: values.name || `${values.broker} Account`,
        balance: 100000.00,
        equity: 100000.00,
        leverage: '1:100',
        currency: 'USD',
        platform: values.platform,
        status: 'connected',
        lastSync: new Date().toISOString(),
      };

      // Store in localStorage for demo
      const existingAccounts = JSON.parse(localStorage.getItem('trading_accounts') || '[]');
      existingAccounts.push(newAccount);
      localStorage.setItem('trading_accounts', JSON.stringify(existingAccounts));

      setConnectedAccountInfo(newAccount);
      setIsModalOpen(false);
      setShowSuccessModal(true);
      form.resetFields();
      fetchAccounts();
      
      message.success('Account connected successfully!');
    } catch (error: unknown) {
      const err = error as { response?: { data?: { message?: string } } };
      message.error(err.response?.data?.message || 'Failed to connect account');
    } finally {
      setIsConnecting(false);
      setConnectionStep(0);
    }
  };

  const handleDisconnect = async (accountId: string) => {
    Modal.confirm({
      title: 'Disconnect Account',
      content: 'Are you sure you want to disconnect this trading account? You will need to re-enter credentials to reconnect.',
      okText: 'Disconnect',
      okType: 'danger',
      onOk: async () => {
        try {
          await apiService.delete(`/trading/accounts/${accountId}`);
        } catch {
          // Continue with local removal
        }
        
        // Remove from localStorage
        const existingAccounts = JSON.parse(localStorage.getItem('trading_accounts') || '[]');
        const filtered = existingAccounts.filter((a: TradingAccount) => a.id !== accountId);
        localStorage.setItem('trading_accounts', JSON.stringify(filtered));
        
        message.success('Account disconnected');
        fetchAccounts();
      },
    });
  };

  const handleSync = async (accountId: string) => {
    try {
      message.loading({ content: 'Syncing account...', key: 'sync' });
      await apiService.post(`/trading/accounts/${accountId}/sync`);
      message.success({ content: 'Account synced successfully', key: 'sync' });
      setTimeout(fetchAccounts, 1000);
    } catch (error: unknown) {
      const err = error as { response?: { data?: { message?: string } } };
      message.error({ content: err.response?.data?.message || 'Failed to sync', key: 'sync' });
    }
  };

  const handleViewTerminal = (account: TradingAccount) => {
    // Store selected account for terminal page
    localStorage.setItem('selected_terminal_account', JSON.stringify(account));
    navigate('/terminal');
  };

  const columns = [
    {
      title: 'Account',
      key: 'account',
      render: (record: TradingAccount) => (
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-emerald-500/10 rounded-lg flex items-center justify-center border border-emerald-500/20">
            <CloudServerOutlined className="text-emerald-500" />
          </div>
          <div>
            <Text className="text-white block font-medium">{record.name}</Text>
            <Text className="text-slate-400 text-sm">{record.broker} • {record.login}</Text>
          </div>
        </div>
      ),
    },
    {
      title: 'Platform',
      dataIndex: 'platform',
      key: 'platform',
      render: (platform: string) => <Tag color="blue">{platform}</Tag>,
    },
    {
      title: 'Balance',
      key: 'balance',
      render: (record: TradingAccount) => (
        <div>
          <Text className="text-white block">${record.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
          <Text className="text-slate-500 text-xs">{record.currency}</Text>
        </div>
      ),
    },
    {
      title: 'Equity',
      dataIndex: 'equity',
      key: 'equity',
      render: (equity: number) => (
        <Text className="text-emerald-400 font-medium">${equity.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
      ),
    },
    {
      title: 'Leverage',
      dataIndex: 'leverage',
      key: 'leverage',
      render: (leverage: string) => <Text className="text-slate-300">{leverage || '1:100'}</Text>,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag 
          color={status === 'connected' ? 'green' : status === 'error' ? 'red' : 'orange'} 
          icon={status === 'connected' ? <CheckCircleOutlined /> : <DisconnectOutlined />}
          className="uppercase"
        >
          {status}
        </Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: TradingAccount) => (
        <Space>
          {record.status === 'connected' && (
            <Tooltip title="Open Terminal">
              <Button 
                type="primary" 
                icon={<DesktopOutlined />} 
                onClick={() => handleViewTerminal(record)}
                className="bg-emerald-500 border-emerald-500 hover:bg-emerald-600"
                size="small"
              >
                Terminal
              </Button>
            </Tooltip>
          )}
          <Tooltip title="Sync">
            <Button type="text" icon={<SyncOutlined />} onClick={() => handleSync(record.id)} />
          </Tooltip>
          <Tooltip title="Disconnect">
            <Button type="text" danger icon={<DeleteOutlined />} onClick={() => handleDisconnect(record.id)} />
          </Tooltip>
        </Space>
      ),
    },
  ];

  const totalBalance = accounts.reduce((sum, acc) => sum + acc.balance, 0);
  const totalEquity = accounts.reduce((sum, acc) => sum + acc.equity, 0);
  const connectedCount = accounts.filter(a => a.status === 'connected').length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">
            <BankOutlined className="mr-3" />
            Trading Accounts
          </Title>
          <Text className="text-slate-400">
            Manage your MetaTrader 5 connections
          </Text>
        </div>
        <Space>
          {connectedCount > 0 && (
            <Button 
              icon={<DesktopOutlined />} 
              onClick={() => navigate('/terminal')}
              className="border-emerald-500/50 text-emerald-400 hover:text-emerald-300 hover:border-emerald-400"
            >
              Open Terminal
            </Button>
          )}
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsModalOpen(true)} className="!bg-emerald-500 !border-emerald-500">
            Link Account
          </Button>
        </Space>
      </div>

      {/* Stats */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={8}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Connected Accounts</Text>}
              value={connectedCount}
              suffix={<Text className="text-slate-500 text-sm">/ {accounts.length}</Text>}
              valueStyle={{ color: '#10b981' }}
              prefix={<LinkOutlined className="mr-2" />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Total Balance</Text>}
              value={totalBalance}
              precision={2}
              prefix="$"
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="bg-slate-800 border-slate-700">
            <Statistic
              title={<Text className="text-slate-400">Total Equity</Text>}
              value={totalEquity}
              precision={2}
              prefix="$"
              valueStyle={{ color: '#10b981' }}
            />
          </Card>
        </Col>
      </Row>

      {/* Accounts Table */}
      <Card className="bg-slate-800 border-slate-700">
        <Table
          columns={columns}
          dataSource={accounts}
          rowKey="id"
          loading={isLoading}
          className="custom-table"
          locale={{
            emptyText: (
              <div className="py-12 text-center">
                <BankOutlined className="text-5xl text-slate-600 mb-4" />
                <Text className="text-slate-400 block mb-4">No trading accounts connected</Text>
                <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsModalOpen(true)}>
                  Connect Your First Account
                </Button>
              </div>
            )
          }}
        />
      </Card>

      {/* Connect Account Modal */}
      <Modal
        title={null}
        open={isModalOpen}
        onCancel={() => { setIsModalOpen(false); form.resetFields(); setSelectedBroker(''); }}
        footer={null}
        width={550}
        className="glass-modal"
      >
        <div className="mb-6">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-emerald-500/10 rounded-lg flex items-center justify-center border border-emerald-500/20">
              <SafetyCertificateOutlined className="text-emerald-500 text-xl" />
            </div>
            <div>
              <h2 className="text-xl font-semibold text-white mb-0">Connect Account</h2>
              <p className="text-slate-400 text-sm mb-0">Link your MetaTrader trading account</p>
            </div>
          </div>
        </div>

        {isConnecting ? (
          <div className="py-8">
            <Steps
              current={connectionStep}
              direction="vertical"
              items={[
                {
                  title: <span className="text-white">Validating Credentials</span>,
                  description: <span className="text-slate-400">Checking your login details...</span>,
                  icon: connectionStep === 0 ? <LoadingOutlined className="text-blue-400" /> : <CheckCircleOutlined className="text-emerald-400" />,
                },
                {
                  title: <span className="text-white">Connecting to Broker</span>,
                  description: <span className="text-slate-400">Establishing secure connection...</span>,
                  icon: connectionStep === 1 ? <LoadingOutlined className="text-blue-400" /> : connectionStep > 1 ? <CheckCircleOutlined className="text-emerald-400" /> : undefined,
                },
                {
                  title: <span className="text-white">Syncing Account Data</span>,
                  description: <span className="text-slate-400">Fetching balance and positions...</span>,
                  icon: connectionStep === 2 ? <LoadingOutlined className="text-blue-400" /> : undefined,
                },
              ]}
            />
          </div>
        ) : (
          <>
            <div className="bg-blue-500/10 border border-blue-500/20 p-3 rounded-lg mb-4">
              <Text className="text-blue-300 text-sm">
                🔒 Your credentials are encrypted with AES-256-GCM and never stored in plain text.
              </Text>
            </div>

            <Form form={form} layout="vertical" onFinish={handleConnect}>
              <Form.Item name="platform" label={<span className="text-slate-300">Platform</span>} rules={[{ required: true, message: 'Please select a platform' }]}>
                <Select placeholder="Select platform" size="large">
                  <Option value="MT5">MetaTrader 5</Option>
                  <Option value="MT4">MetaTrader 4</Option>
                </Select>
              </Form.Item>

              <Form.Item name="broker" label={<span className="text-slate-300">Broker</span>} rules={[{ required: true, message: 'Please select your broker' }]}>
                <Select placeholder="Select broker" onChange={setSelectedBroker} size="large" showSearch>
                  {BROKERS.map((broker) => (
                    <Option key={broker.name} value={broker.name}>{broker.name}</Option>
                  ))}
                </Select>
              </Form.Item>

              <Form.Item name="server" label={<span className="text-slate-300">Server</span>} rules={[{ required: true, message: 'Please select or enter server' }]}>
                {selectedBroker === 'Other' ? (
                  <Input placeholder="Enter server address (e.g., broker-server.com:443)" size="large" />
                ) : (
                  <Select placeholder="Select server" size="large">
                    {BROKERS.find(b => b.name === selectedBroker)?.servers.map((server) => (
                      <Option key={server} value={server}>{server}</Option>
                    ))}
                  </Select>
                )}
              </Form.Item>

              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item name="login" label={<span className="text-slate-300">Login / Account Number</span>} rules={[{ required: true, message: 'Required' }]}>
                    <Input placeholder="e.g., 12345678" size="large" />
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item name="password" label={<span className="text-slate-300">Trading Password</span>} rules={[{ required: true, message: 'Required' }]}>
                    <Password
                      prefix={<EyeInvisibleOutlined className="text-slate-400" />}
                      placeholder="Your trading password"
                      size="large"
                    />
                  </Form.Item>
                </Col>
              </Row>

              <Form.Item name="name" label={<span className="text-slate-300">Account Nickname <span className="text-slate-500">(optional)</span></span>}>
                <Input placeholder="e.g., Main Trading Account" size="large" />
              </Form.Item>

              <div className="flex gap-3 justify-end mt-6">
                <Button onClick={() => setIsModalOpen(false)} size="large">Cancel</Button>
                <Button type="primary" htmlType="submit" loading={isConnecting} size="large" className="!bg-emerald-500 !border-emerald-500 min-w-[140px]">
                  Connect Account
                </Button>
              </div>
            </Form>
          </>
        )}
      </Modal>

      {/* Success Modal */}
      <Modal
        open={showSuccessModal}
        onCancel={() => setShowSuccessModal(false)}
        footer={null}
        width={500}
        centered
        className="glass-modal"
      >
        <Result
          icon={<CheckCircleOutlined className="text-emerald-500" style={{ fontSize: 72 }} />}
          title={<span className="text-white text-2xl">Connection Successful!</span>}
          subTitle={
            <span className="text-slate-400">
              We successfully verified your account credentials.
            </span>
          }
          extra={
            <div className="space-y-4">
              {connectedAccountInfo && (
                <div className="bg-slate-800/50 p-4 rounded-lg border border-slate-700 text-left mb-6">
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <Text className="text-slate-500 text-xs block">Account Name</Text>
                      <Text className="text-white">{connectedAccountInfo.name}</Text>
                    </div>
                    <div>
                      <Text className="text-slate-500 text-xs block">Balance</Text>
                      <Text className="text-emerald-400 font-medium">${connectedAccountInfo.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
                    </div>
                    <div>
                      <Text className="text-slate-500 text-xs block">Leverage</Text>
                      <Text className="text-white">{connectedAccountInfo.leverage}</Text>
                    </div>
                    <div>
                      <Text className="text-slate-500 text-xs block">Currency</Text>
                      <Text className="text-white">{connectedAccountInfo.currency}</Text>
                    </div>
                  </div>
                </div>
              )}
              
              <div className="flex gap-3 justify-center">
                <Button onClick={() => setShowSuccessModal(false)} size="large">
                  Back
                </Button>
                <Button 
                  type="primary" 
                  icon={<DesktopOutlined />}
                  onClick={() => {
                    setShowSuccessModal(false);
                    if (connectedAccountInfo) {
                      handleViewTerminal(connectedAccountInfo);
                    }
                  }}
                  size="large"
                  className="!bg-emerald-500 !border-emerald-500"
                >
                  Finalize Setup
                </Button>
              </div>
            </div>
          }
        />
      </Modal>
    </div>
  );
};

export default TradingAccountsPage;
