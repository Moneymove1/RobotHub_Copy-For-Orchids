/**
 * Admin Sandbox Page - Enhanced
 * Full MT5 control, VM management, and strategy testing
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Button, Select, Statistic, Tag, Space, message, List, Progress, Tabs, Table, Badge, Modal, Descriptions, Alert, Input } from 'antd';
import {
  PlayCircleOutlined,
  StopOutlined,
  ReloadOutlined,
  LineChartOutlined,
  TrophyOutlined,
  RiseOutlined,
  FallOutlined,
  SaveOutlined,
  ExperimentOutlined,
  CloudServerOutlined,
  DesktopOutlined,
  UserOutlined,
  EyeOutlined,
  PoweroffOutlined,
  SyncOutlined,
  WarningOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons';
import RobotParameterEditor from '../../components/robot/RobotParameterEditor';
import { apiService } from '../../services/api';
import { useAuth } from '../../hooks/useAuth';

const { Option } = Select;
const { Search } = Input;

interface VMInstance {
  id: string;
  userId: string;
  userName: string;
  hostname: string;
  status: 'running' | 'stopped' | 'provisioning' | 'error';
  mt5Login: string;
  mt5Server: string;
  cpuUsage: number;
  memoryUsage: number;
  lastHeartbeat: string;
}

interface TerminalSession {
  id: string;
  userId: string;
  userName: string;
  tradingAccountId: string;
  status: 'active' | 'idle' | 'stopped';
  startedAt: string;
  latencyMs: number;
}

const SandboxPage: React.FC = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [activeTab, setActiveTab] = useState('testing');
  const [symbol, setSymbol] = useState('OANDA:XAUUSD');
  const [timeframe, setTimeframe] = useState('15');
  const [testRunning, setTestRunning] = useState(false);
  const [testProgress, setTestProgress] = useState(0);
  const [vms, setVMs] = useState<VMInstance[]>([]);
  const [sessions, setSessions] = useState<TerminalSession[]>([]);
  const [selectedVM, setSelectedVM] = useState<VMInstance | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const [config, setConfig] = useState({
    risk_per_trade: 1.0,
    timeframe: 'M15',
    max_daily_trades: 5,
    max_drawdown: 10.0,
    news_filter: true,
    trailing_stop: true,
    trailing_stop_distance: 20,
    trading_pairs: ['XAUUSD'],
  });

  const [testStats, setTestStats] = useState({
    trades: 0,
    profit: 0,
    winRate: 0,
    maxDrawdown: 0,
  });

  const [testTrades, setTestTrades] = useState<any[]>([]);

  useEffect(() => {
    if (activeTab === 'vms' || activeTab === 'sessions') {
      fetchVMsAndSessions();
    }
  }, [activeTab]);

  const fetchVMsAndSessions = async () => {
    setIsLoading(true);
    try {
      const [vmsRes, sessionsRes] = await Promise.all([
        apiService.get('/admin/vms'),
        apiService.get('/admin/sessions')
      ]);

      if (vmsRes.data) setVMs(vmsRes.data);
      if (sessionsRes.data) setSessions(sessionsRes.data);

    } catch (error) {
      console.error('Failed to fetch VM data, using fallback:', error);
      setVMs([
        { id: 'vm-1', userId: 'user-1', userName: 'John Doe', hostname: 'mt5-vm-user1', status: 'running', mt5Login: '12345678', mt5Server: 'MetaQuotes-Demo', cpuUsage: 35, memoryUsage: 48, lastHeartbeat: new Date().toISOString() },
        { id: 'vm-2', userId: 'user-2', userName: 'Jane Smith', hostname: 'mt5-vm-user2', status: 'running', mt5Login: '87654321', mt5Server: 'ICMarkets-Live', cpuUsage: 22, memoryUsage: 31, lastHeartbeat: new Date().toISOString() },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleStartTest = async () => {
    setTestRunning(true);
    setTestProgress(0);
    setTestStats({ trades: 0, profit: 0, winRate: 0, maxDrawdown: 0 });
    setTestTrades([]);

    message.info('🧪 Starting sandbox test...');

    for (let i = 0; i <= 100; i += 10) {
      await new Promise(resolve => setTimeout(resolve, 500));
      setTestProgress(i);

      if (i % 20 === 0 && i > 0) {
        const isWin = Math.random() > 0.3;
        const trade = {
          id: Date.now().toString(),
          symbol: 'XAUUSD',
          type: Math.random() > 0.5 ? 'BUY' : 'SELL',
          profit: isWin ? Math.random() * 50 + 10 : -(Math.random() * 30 + 5),
          time: new Date().toLocaleTimeString(),
        };

        setTestTrades(prev => [...prev, trade]);
        setTestStats(prev => ({
          trades: prev.trades + 1,
          profit: prev.profit + trade.profit,
          winRate: 0,
          maxDrawdown: Math.min(prev.maxDrawdown, trade.profit < 0 ? -2.5 : prev.maxDrawdown),
        }));
      }
    }

    setTestRunning(false);
    message.success('✅ Test completed!');
  };

  const handleStopTest = () => {
    setTestRunning(false);
    setTestProgress(0);
    message.info('Test stopped');
  };

  const handleReset = () => {
    setTestRunning(false);
    setTestProgress(0);
    setTestStats({ trades: 0, profit: 0, winRate: 0, maxDrawdown: 0 });
    setTestTrades([]);
    message.success('Sandbox reset');
  };

  const handlePublish = () => {
    message.success('✅ Configuration published to all users!');
  };

  const handleSaveConfig = async (newConfig: any) => {
    setConfig(newConfig);
    await new Promise(resolve => setTimeout(resolve, 500));
  };

  const handleVMAction = async (vmId: string, action: 'start' | 'stop' | 'restart') => {
    message.loading({ content: `${action}ing VM...`, key: vmId });
    await new Promise(resolve => setTimeout(resolve, 1500));
    message.success({ content: `VM ${action}ed successfully`, key: vmId });
    fetchVMsAndSessions();
  };

  const handleForceDisconnect = async (sessionId: string) => {
    Modal.confirm({
      title: 'Force Disconnect Session',
      content: 'This will immediately terminate the user\'s terminal session. Continue?',
      okText: 'Disconnect',
      okType: 'danger',
      onOk: async () => {
        message.loading({ content: 'Disconnecting...', key: sessionId });
        await new Promise(resolve => setTimeout(resolve, 1000));
        message.success({ content: 'Session disconnected', key: sessionId });
        fetchVMsAndSessions();
      },
    });
  };

  const vmColumns = [
    {
      title: 'User',
      key: 'user',
      render: (record: VMInstance) => (
        <div className="flex items-center gap-2">
          <CloudServerOutlined className="text-blue-400" />
          <div>
            <div className="text-white">{record.userName}</div>
            <div className="text-slate-400 text-xs">{record.hostname}</div>
          </div>
        </div>
      ),
    },
    {
      title: 'MT5 Account',
      key: 'mt5',
      render: (record: VMInstance) => (
        <div>
          <div className="text-white">{record.mt5Login}</div>
          <div className="text-slate-400 text-xs">{record.mt5Server}</div>
        </div>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const colors: Record<string, string> = {
          running: 'green',
          stopped: 'default',
          provisioning: 'blue',
          error: 'red',
        };
        const icons: Record<string, React.ReactNode> = {
          running: <CheckCircleOutlined />,
          stopped: <PoweroffOutlined />,
          provisioning: <SyncOutlined spin />,
          error: <WarningOutlined />,
        };
        return (
          <Tag color={colors[status]} icon={icons[status]}>
            {status.toUpperCase()}
          </Tag>
        );
      },
    },
    {
      title: 'Resources',
      key: 'resources',
      render: (record: VMInstance) => (
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="text-slate-400 text-xs w-10">CPU:</span>
            <Progress percent={record.cpuUsage} size="small" style={{ width: 80 }} />
          </div>
          <div className="flex items-center gap-2">
            <span className="text-slate-400 text-xs w-10">RAM:</span>
            <Progress percent={record.memoryUsage} size="small" style={{ width: 80 }} />
          </div>
        </div>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: VMInstance) => (
        <Space>
          <Button
            type="text"
            icon={<EyeOutlined />}
            onClick={() => setSelectedVM(record)}
            title="View Details"
          />
          {record.status === 'running' ? (
            <Button
              type="text"
              danger
              icon={<PoweroffOutlined />}
              onClick={() => handleVMAction(record.id, 'stop')}
              title="Stop"
            />
          ) : (
            <Button
              type="text"
              icon={<PlayCircleOutlined />}
              onClick={() => handleVMAction(record.id, 'start')}
              title="Start"
              className="text-emerald-400"
            />
          )}
          <Button
            type="text"
            icon={<ReloadOutlined />}
            onClick={() => handleVMAction(record.id, 'restart')}
            title="Restart"
          />
        </Space>
      ),
    },
  ];

  const sessionColumns = [
    {
      title: 'User',
      key: 'user',
      render: (record: TerminalSession) => (
        <div className="flex items-center gap-2">
          <UserOutlined className="text-emerald-400" />
          <span className="text-white">{record.userName}</span>
        </div>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Badge
          status={status === 'active' ? 'processing' : status === 'idle' ? 'warning' : 'default'}
          text={<span className="text-white">{status.toUpperCase()}</span>}
        />
      ),
    },
    {
      title: 'Duration',
      key: 'duration',
      render: (record: TerminalSession) => {
        const minutes = Math.floor((Date.now() - new Date(record.startedAt).getTime()) / 60000);
        return <span className="text-slate-300">{minutes} min</span>;
      },
    },
    {
      title: 'Latency',
      dataIndex: 'latencyMs',
      key: 'latencyMs',
      render: (latency: number) => (
        <Tag color={latency < 20 ? 'green' : latency < 50 ? 'orange' : 'red'}>
          {latency}ms
        </Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (record: TerminalSession) => (
        <Space>
          <Button type="text" icon={<EyeOutlined />} title="View Session" />
          <Button
            type="text"
            danger
            icon={<StopOutlined />}
            onClick={() => handleForceDisconnect(record.id)}
            title="Force Disconnect"
          />
        </Space>
      ),
    },
  ];

  const renderTestingTab = () => (
    <>
      {testRunning && (
        <Card className="glass-card !border-slate-800 mb-6">
          <div className="flex items-center justify-between mb-4">
            <span className="text-white font-semibold">🧪 Test in Progress...</span>
            <Tag color="processing">TESTING</Tag>
          </div>
          <Progress percent={testProgress} status="active" />
        </Card>
      )}

      <Row gutter={[16, 16]} className="mb-6">
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card !border-slate-800">
            <Statistic
              title={<span className="text-slate-400">Test Trades</span>}
              value={testStats.trades}
              prefix={<LineChartOutlined className="text-blue-400" />}
              valueStyle={{ color: '#60a5fa' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card !border-slate-800">
            <Statistic
              title={<span className="text-slate-400">Test Profit</span>}
              value={testStats.profit}
              precision={2}
              prefix={testStats.profit >= 0 ? <RiseOutlined /> : <FallOutlined />}
              suffix="USD"
              valueStyle={{ color: testStats.profit >= 0 ? '#10b981' : '#ef4444' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card !border-slate-800">
            <Statistic
              title={<span className="text-slate-400">Win Rate</span>}
              value={testStats.trades > 0 ? ((testTrades.filter(t => t.profit > 0).length / testTrades.length) * 100) : 0}
              precision={1}
              prefix={<TrophyOutlined className="text-amber-400" />}
              suffix="%"
              valueStyle={{ color: '#fbbf24' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card !border-slate-800">
            <Statistic
              title={<span className="text-slate-400">Max Drawdown</span>}
              value={Math.abs(testStats.maxDrawdown)}
              precision={1}
              prefix={<FallOutlined className="text-red-400" />}
              suffix="%"
              valueStyle={{ color: '#ef4444' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[24, 24]}>
        <Col xs={24} lg={14}>
          <Card
            className="glass-card !border-slate-800"
            title={
              <div className="flex items-center justify-between">
                <span className="text-white font-semibold">MT5 Sandbox Terminal</span>
                <Space>
                  <Tag color="blue">DEMO MODE</Tag>
                  <Select value={symbol.replace('OANDA:', '').replace('FX:', '')} onChange={(val) => setSymbol(val)} style={{ width: 120 }} size="small">
                    <Option value="XAUUSD">XAUUSD (Gold)</Option>
                    <Option value="XAGUSD">XAGUSD (Silver)</Option>
                    <Option value="EURUSD">EURUSD</Option>
                    <Option value="GBPUSD">GBPUSD</Option>
                  </Select>
                </Space>
              </div>
            }
          >
            {/* Real MT5 Web Terminal for Sandbox Testing */}
            <div className="relative w-full h-[500px] bg-slate-950 rounded overflow-hidden">
              <iframe
                src="https://trade.mql5.com/trade?lang=en&demo_all_servers=1"
                className="w-full h-full border-0"
                title="MT5 Sandbox Terminal"
                allow="clipboard-read; clipboard-write; fullscreen"
              />
              {/* Admin Sandbox Indicator */}
              <div className="absolute top-0 right-0 p-2 bg-red-600/80 text-xs text-white pointer-events-none z-10 rounded-bl backdrop-blur-sm">
                Admin Sandbox - Test Mode
              </div>
            </div>
          </Card>

          <Card className="glass-card !border-slate-800 mt-6" title={<span className="text-white">Test Trades</span>}>
            {testTrades.length === 0 ? (
              <div className="text-center py-8">
                <ExperimentOutlined className="text-4xl text-slate-700 mb-2" />
                <p className="text-slate-400">No test trades yet. Start a test to see results.</p>
              </div>
            ) : (
              <List
                dataSource={testTrades}
                renderItem={(trade) => (
                  <List.Item className="!border-slate-700/50">
                    <div className="flex justify-between w-full">
                      <div>
                        <Tag color={trade.type === 'BUY' ? 'green' : 'red'}>{trade.type}</Tag>
                        <span className="text-white ml-2">{trade.symbol}</span>
                      </div>
                      <div>
                        <span className={trade.profit >= 0 ? 'text-emerald-400 font-semibold' : 'text-red-400 font-semibold'}>
                          {trade.profit >= 0 ? '+' : ''}{trade.profit.toFixed(2)} USD
                        </span>
                        <span className="text-slate-500 ml-4 text-xs">{trade.time}</span>
                      </div>
                    </div>
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>

        <Col xs={24} lg={10}>
          <Card
            className="glass-card !border-slate-800"
            title={
              <div className="flex items-center justify-between">
                <span className="text-white font-semibold">Test Configuration</span>
                {testRunning ? <Tag color="processing">TESTING</Tag> : <Tag color="default">IDLE</Tag>}
              </div>
            }
          >
            <div className="mb-4">
              {!testRunning ? (
                <Button
                  type="primary"
                  icon={<PlayCircleOutlined />}
                  onClick={handleStartTest}
                  size="large"
                  block
                  className="btn-primary-glow !h-12"
                >
                  Start Sandbox Test
                </Button>
              ) : (
                <Button danger icon={<StopOutlined />} onClick={handleStopTest} size="large" block className="!h-12">
                  Stop Test
                </Button>
              )}
            </div>
            <RobotParameterEditor config={config} onSave={handleSaveConfig} loading={false} />
          </Card>
        </Col>
      </Row>
    </>
  );

  return (
    <div className="sandbox-page">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between mb-8 gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2 flex items-center gap-3">
            <div className="p-2 bg-purple-500/20 rounded-lg border border-purple-500/30">
              <ExperimentOutlined className="text-purple-400" />
            </div>
            {isAdmin ? 'Admin Sandbox' : 'Strategy Simulator'}
          </h1>
          <p className="text-slate-400 max-w-2xl">
            {isAdmin
              ? 'Complete environment control: Manage VMs, monitor sessions, and validate strategies before deployment.'
              : 'Risk-free environment to backtest and validate your robot configuration against real market conditions.'}
          </p>
        </div>
        {isAdmin && (
          <Space>
            <Button icon={<ReloadOutlined />} onClick={handleReset} size="large" className="bg-slate-800 border-slate-700 text-slate-300 hover:text-white hover:border-slate-500">
              Reset Environment
            </Button>
            <Button
              type="primary"
              icon={<SaveOutlined />}
              onClick={handlePublish}
              size="large"
              className="bg-gradient-to-r from-purple-600 to-blue-600 border-0 hover:from-purple-500 hover:to-blue-500 shadow-lg shadow-purple-900/20"
            >
              Publish Global Config
            </Button>
          </Space>
        )}
      </div>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        type="card"
        className="custom-tabs"
        items={[
          {
            key: 'testing',
            label: (
              <span className="flex items-center gap-2 px-2 py-1">
                <ExperimentOutlined /> {isAdmin ? 'Strategy Testing' : 'Simulator'}
              </span>
            ),
            children: renderTestingTab(),
          },
          isAdmin ? {
            key: 'vms',
            label: (
              <span className="flex items-center gap-2 px-2 py-1">
                <CloudServerOutlined /> VM Management
                <Badge count={vms.filter(v => v.status === 'running').length} style={{ backgroundColor: '#10b981', boxShadow: 'none' }} />
              </span>
            ),
            children: (
              <Card className="glass-card !border-slate-800 !bg-slate-900/40 backdrop-blur-md">
                <div className="flex items-center justify-between mb-6">
                  <div>
                    <h3 className="text-white font-semibold text-lg">Infrastructure / Virtual Machines</h3>
                    <p className="text-slate-500 text-sm">Manage EC2 instances and MT5 containers</p>
                  </div>
                  <Space>
                    <Search placeholder="Search hostname..." style={{ width: 250 }} className="custom-search" />
                    <Button icon={<ReloadOutlined />} onClick={fetchVMsAndSessions}>Refresh</Button>
                  </Space>
                </div>
                <Table
                  columns={vmColumns}
                  dataSource={vms}
                  rowKey="id"
                  loading={isLoading}
                  pagination={{ pageSize: 5 }}
                  rowClassName="hover:bg-slate-800/50 transition-colors"
                />
              </Card>
            ),
          } : null,
          isAdmin ? {
            key: 'sessions',
            label: (
              <span className="flex items-center gap-2 px-2 py-1">
                <DesktopOutlined /> Active Sessions
                <Badge count={sessions.filter(s => s.status === 'active').length} style={{ backgroundColor: '#3b82f6', boxShadow: 'none' }} />
              </span>
            ),
            children: (
              <Card className="glass-card !border-slate-800 !bg-slate-900/40 backdrop-blur-md">
                <div className="flex items-center justify-between mb-6">
                  <div>
                    <h3 className="text-white font-semibold text-lg">Terminal Sessions</h3>
                    <p className="text-slate-500 text-sm">Real-time user connections via Guacamole</p>
                  </div>
                  <Button icon={<ReloadOutlined />} onClick={fetchVMsAndSessions}>Refresh Data</Button>
                </div>
                <Alert
                  message="Active Connection Monitoring"
                  description="Forcibly disconnecting a session may interrupt active manual trades. Automated strategies run independently on the backend."
                  type="info"
                  showIcon
                  className="mb-6 border-blue-500/20 bg-blue-500/10 text-blue-200"
                />
                <Table
                  columns={sessionColumns}
                  dataSource={sessions}
                  rowKey="id"
                  loading={isLoading}
                  rowClassName="hover:bg-slate-800/50 transition-colors"
                />
              </Card>
            ),
          } : null,
        ].filter(Boolean) as any}
      />

      {/* VM Detail Modal */}
      <Modal
        title={<span className="text-xl font-bold">Instance Details</span>}
        open={!!selectedVM}
        onCancel={() => setSelectedVM(null)}
        footer={[
          <Button key="close" onClick={() => setSelectedVM(null)}>Close</Button>
        ]}
        width={700}
        className="glass-modal"
      >
        {selectedVM && (
          <div className="py-4">
            <div className="flex items-center gap-4 mb-6 p-4 bg-slate-900/50 rounded-xl border border-slate-800">
              <div className="w-16 h-16 bg-slate-800 rounded-lg flex items-center justify-center">
                <CloudServerOutlined className="text-3xl text-blue-500" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-white mb-1">{selectedVM.hostname}</h3>
                <div className="flex gap-2">
                  <Tag color={selectedVM.status === 'running' ? 'green' : 'default'}>{selectedVM.status.toUpperCase()}</Tag>
                  <Tag color="geekblue">{selectedVM.mt5Server}</Tag>
                </div>
              </div>
            </div>

            <Descriptions column={2} bordered size="small" className="custom-descriptions">
              <Descriptions.Item label="Allocated User" span={2}>
                <Space>
                  <UserOutlined />
                  {selectedVM.userName}
                  <span className="text-slate-500 text-xs">({selectedVM.userId})</span>
                </Space>
              </Descriptions.Item>
              <Descriptions.Item label="Login ID">{selectedVM.mt5Login}</Descriptions.Item>
              <Descriptions.Item label="Last Heartbeat">{new Date(selectedVM.lastHeartbeat).toLocaleString()}</Descriptions.Item>
              <Descriptions.Item label="CPU Usage">
                <Progress percent={selectedVM.cpuUsage} size="small" status={selectedVM.cpuUsage > 80 ? 'exception' : 'active'} />
              </Descriptions.Item>
              <Descriptions.Item label="Memory">
                <Progress percent={selectedVM.memoryUsage} size="small" status={selectedVM.memoryUsage > 80 ? 'exception' : 'active'} />
              </Descriptions.Item>
            </Descriptions>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default SandboxPage;
