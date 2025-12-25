/**
 * Signals Page
 * Trading signals with real-time updates and configuration
 */
import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Typography, Table, Tag, Space, Button, Select, Tabs, Input, message, Badge, Statistic } from 'antd';
import {
  SignalFilled, RiseOutlined, FallOutlined,
  BellOutlined, TrophyOutlined, BarChartOutlined,
  UsergroupAddOutlined, CodeOutlined, EyeOutlined, SaveOutlined
} from '@ant-design/icons';
import { useAuth } from '../../hooks/useAuth';
import { useWebSocket } from '../../hooks/useWebSocket';
import { useCapabilities } from '../../hooks/useCapabilities';
import LockedCard from '../../components/common/LockedCard';
import TradingViewWidget from '../../components/trading/TradingViewWidget';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;
const { TextArea } = Input;

interface Signal {
  id: string;
  pair: string;
  type: string;
  entry: number;
  stopLoss: number;
  takeProfit: number[];
  status: string;
  result: number | null;
  sentAt: string;
  closedAt: string | null;
}

interface SignalStats {
  totalSignals: number;
  winRate: number;
  avgProfit: number;
  avgLoss: number;
}

// Mock python script for configuration
const DEFAULT_PYTHON_SCRIPT = `
# Trend Following Signal Strategy
def analyze_market(data):
    trend = calculate_ema(data, period=200)
    rsi = calculate_rsi(data, period=14)
    
    if data['close'] > trend and rsi < 30:
        return Signal(type='BUY', entry=data['close'], sl=data['low']*0.99, tp=data['close']*1.02)
    
    if data['close'] < trend and rsi > 70:
        return Signal(type='SELL', entry=data['close'], sl=data['high']*1.01, tp=data['close']*0.98)
        
    return None
`;

const SignalsPage: React.FC = () => {
  const { user } = useAuth();
  const { hasCapability } = useCapabilities();
  const { lastMessage } = useWebSocket();
  const isAdmin = user?.role === 'admin';

  const [signals, setSignals] = useState<Signal[]>([]);
  const [stats, setStats] = useState<SignalStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [filter, setFilter] = useState<string>('all');
  const [pairFilter, setPairFilter] = useState<string>('all');
  const [activeTab, setActiveTab] = useState('signals');

  // Configuration State
  const [pythonScript, setPythonScript] = useState(DEFAULT_PYTHON_SCRIPT);
  const [isConfigChanged, setIsConfigChanged] = useState(false);

  // Admin Subscribers Data
  const [subscribers, setSubscribers] = useState([
    { id: '1', name: 'John Doe', email: 'john@example.com', plan: 'Premium', joined: '2025-10-12', status: 'active' },
    { id: '2', name: 'Jane Smith', email: 'jane@example.com', plan: 'Basic', joined: '2025-11-05', status: 'active' },
    { id: '3', name: 'Mike Ross', email: 'mike@example.com', plan: 'Premium', joined: '2025-12-01', status: 'expired' },
  ]);

  useEffect(() => {
    if (hasCapability('signals')) {
      fetchSignals();
    } else {
      setIsLoading(false);
    }
  }, [hasCapability, filter, pairFilter]);

  // Handle real-time signal updates
  useEffect(() => {
    if (lastMessage?.type === 'signal') {
      setSignals(prev => [lastMessage.payload, ...prev]);
    }
  }, [lastMessage]);

  const fetchSignals = async () => {
    try {
      setIsLoading(true);
      let url = '/signals?limit=50';
      if (filter !== 'all') url += `&status=${filter}`;
      if (pairFilter !== 'all') url += `&pair=${pairFilter}`;

      // Simulating API delay and data
      await new Promise(r => setTimeout(r, 600));

      setSignals([
        { id: '1', pair: 'EUR/USD', type: 'buy', entry: 1.0855, stopLoss: 1.0820, takeProfit: [1.0890, 1.0920], status: 'active', result: null, sentAt: new Date().toISOString(), closedAt: null },
        { id: '2', pair: 'GBP/USD', type: 'sell', entry: 1.2650, stopLoss: 1.2700, takeProfit: [1.2600, 1.2550], status: 'closed', result: 45, sentAt: new Date(Date.now() - 3600000).toISOString(), closedAt: new Date().toISOString() },
        { id: '3', pair: 'USD/JPY', type: 'buy', entry: 149.50, stopLoss: 149.00, takeProfit: [150.00, 150.50], status: 'closed', result: -35, sentAt: new Date(Date.now() - 7200000).toISOString(), closedAt: new Date().toISOString() },
        { id: '4', pair: 'XAU/USD', type: 'buy', entry: 2035.50, stopLoss: 2025.00, takeProfit: [2050.00, 2065.00], status: 'active', result: 120, sentAt: new Date(Date.now() - 1800000).toISOString(), closedAt: null },
      ]);
      setStats({ totalSignals: 156, winRate: 72.5, avgProfit: 45.2, avgLoss: 28.5 });
    } catch (error) {
      console.error('Failed to fetch signals:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveConfig = () => {
    message.loading('Validating Python script...');
    setTimeout(() => {
      message.success('Signal strategy updated successfully');
      setIsConfigChanged(false);
    }, 1500);
  };

  if (!hasCapability('signals')) {
    return (
      <div className="max-w-2xl mx-auto py-12">
        <LockedCard
          title="Trading Signals"
          description="Get professional trading signals delivered in real-time"
          productSku="signals_monthly"
          features={[
            'Real-time signal alerts',
            'Multiple currency pairs',
            'Entry, SL & TP levels',
            'Risk management guidance',
            'Signal performance stats',
          ]}
          price={150}
          billingInterval="monthly"
        />
      </div>
    );
  }

  const columns = [
    { title: 'Pair', dataIndex: 'pair', key: 'pair', render: (text: string) => <b className="text-white">{text}</b> },
    {
      title: 'Type', dataIndex: 'type', key: 'type',
      render: (type: string) => <Tag color={type === 'buy' ? 'green' : 'red'}>{type.toUpperCase()}</Tag>
    },
    { title: 'Entry', dataIndex: 'entry', key: 'entry', render: (val: number) => val.toFixed(5) },
    { title: 'Stop Loss', dataIndex: 'stopLoss', key: 'stopLoss', className: 'text-red-400' },
    {
      title: 'Take Profit', dataIndex: 'takeProfit', key: 'takeProfit',
      render: (tps: number[]) => tps.map(tp => tp.toFixed(5)).join(', ')
    },
    {
      title: 'Status', dataIndex: 'status', key: 'status',
      render: (status: string) => {
        const colors: Record<string, string> = { active: 'processing', closed: 'default', cancelled: 'warning' };
        return <Tag color={colors[status]} className="capitalize">{status}</Tag>;
      }
    },
    {
      title: 'Result', dataIndex: 'result', key: 'result',
      render: (res: number | null) => res ? <span className={res > 0 ? 'text-green-400' : 'text-red-400'}>{res > 0 ? '+' : ''}{res} pips</span> : '-'
    },
    { title: 'Time', dataIndex: 'sentAt', key: 'sentAt', render: (date: string) => new Date(date).toLocaleTimeString() }
  ];

  return (
    <div className="h-[calc(100vh-64px)] overflow-hidden flex flex-col p-4 gap-4">
      {/* Header */}
      <div className="flex items-center justify-between bg-slate-900/50 p-4 rounded-xl border border-slate-800 backdrop-blur-sm flex-shrink-0">
        <div className="flex items-center gap-4">
          <h1 className="text-xl font-bold text-white flex items-center gap-2 m-0">
            <SignalFilled className="text-blue-400" />
            Signals Dashboard
          </h1>
          <div className="h-6 w-px bg-slate-700" />
          <Tabs
            activeKey={activeTab}
            onChange={setActiveTab}
            className="custom-tabs-minimal"
            size="small"
            items={[
              { key: 'signals', label: <span><BarChartOutlined /> Live Signals</span> },
              { key: 'chart', label: <span><EyeOutlined /> Chart View</span> },
              isAdmin ? { key: 'config', label: <span><CodeOutlined /> Strategy Config</span> } : null,
              isAdmin ? { key: 'subscribers', label: <span><UsergroupAddOutlined /> Subscribers</span> } : null,
            ].filter(Boolean) as any}
          />
        </div>
        <Button type="primary" icon={<BellOutlined />}>Notifications</Button>
      </div>

      {/* Content Area */}
      <div className="flex-1 overflow-hidden min-h-0 bg-slate-900/30 rounded-xl border border-slate-800 p-0 relative">

        {/* VIEW 1: SIGNALS LIST + STATS */}
        {activeTab === 'signals' && (
          <div className="h-full flex flex-col overflow-y-auto p-6 space-y-6">
            {/* Stats Row */}
            {stats && (
              <Row gutter={[16, 16]}>
                <Col span={6}>
                  <Card className="glass-card !border-slate-800 !bg-slate-900/50">
                    <Statistic title={<span className="text-slate-400">Total Signals</span>} value={stats.totalSignals} valueStyle={{ color: 'white' }} prefix={<SignalFilled />} />
                  </Card>
                </Col>
                <Col span={6}>
                  <Card className="glass-card !border-slate-800 !bg-slate-900/50">
                    <Statistic title={<span className="text-slate-400">Win Rate</span>} value={stats.winRate} precision={1} suffix="%" valueStyle={{ color: '#10b981' }} prefix={<TrophyOutlined />} />
                  </Card>
                </Col>
                <Col span={6}>
                  <Card className="glass-card !border-slate-800 !bg-slate-900/50">
                    <Statistic title={<span className="text-slate-400">Avg Win</span>} value={stats.avgProfit} suffix="pips" valueStyle={{ color: '#10b981' }} prefix={<RiseOutlined />} />
                  </Card>
                </Col>
                <Col span={6}>
                  <Card className="glass-card !border-slate-800 !bg-slate-900/50">
                    <Statistic title={<span className="text-slate-400">Avg Loss</span>} value={stats.avgLoss} suffix="pips" valueStyle={{ color: '#ef4444' }} prefix={<FallOutlined />} />
                  </Card>
                </Col>
              </Row>
            )}

            {/* Filters */}
            <div className="flex gap-4 mb-2">
              <Select value={filter} onChange={setFilter} className="w-40" placeholder="Filter Status">
                <Option value="all">All Status</Option>
                <Option value="active">Active</Option>
                <Option value="closed">Closed</Option>
              </Select>
              <Select value={pairFilter} onChange={setPairFilter} className="w-40" placeholder="Filter Pair">
                <Option value="all">All Pairs</Option>
                <Option value="EUR/USD">EUR/USD</Option>
                <Option value="GBP/USD">GBP/USD</Option>
                <Option value="USD/JPY">USD/JPY</Option>
              </Select>
            </div>

            {/* Table */}
            <Table
              columns={columns}
              dataSource={signals}
              rowKey="id"
              pagination={{ pageSize: 10 }}
              className="glass-table"
            />
          </div>
        )}

        {/* VIEW 2: CHART VIEW (Split View) */}
        {activeTab === 'chart' && (
          <div className="h-full flex flex-col md:flex-row">
            <div className="flex-1 bg-black relative border-r border-slate-800 h-full">
              <div style={{ height: '100%', width: '100%' }}>
                <TradingViewWidget
                  symbol="FX:EURUSD"
                  interval="60"
                  theme="dark"
                  height={undefined} // Let it take parent height if CSS handles it, or use fixed
                  width="100%"
                />
              </div>
            </div>
            <div className="w-full md:w-[400px] bg-slate-900/90 overflow-y-auto border-t md:border-t-0 md:border-l border-slate-800">
              <div className="p-4 border-b border-slate-800 font-bold text-white flex justify-between sticky top-0 bg-slate-900 z-10">
                <span>Active Signals</span>
                <Badge count={signals.filter(s => s.status === 'active').length} />
              </div>
              <div className="divide-y divide-slate-800">
                {signals.map(signal => (
                  <div key={signal.id} className="p-4 hover:bg-slate-800 transition-colors cursor-pointer group">
                    <div className="flex justify-between items-center mb-2">
                      <span className="font-bold text-white">{signal.pair}</span>
                      <Tag color={signal.type === 'buy' ? 'green' : 'red'}>{signal.type.toUpperCase()}</Tag>
                    </div>
                    <div className="text-xs text-slate-400 grid grid-cols-2 gap-2">
                      <span>Entry: <span className="text-white">{signal.entry}</span></span>
                      <span>SL: <span className="text-red-400">{signal.stopLoss}</span></span>
                      <span className="col-span-2">TP: <span className="text-green-400">{signal.takeProfit.join(', ')}</span></span>
                    </div>
                    <div className="mt-2 text-[10px] text-slate-500 text-right">
                      {new Date(signal.sentAt).toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* VIEW 3: STRATEGY CONFIG (Admin Only) */}
        {isAdmin && activeTab === 'config' && (
          <div className="h-full flex flex-col p-6 max-w-4xl mx-auto w-full">
            <div className="flex justify-between items-center mb-4">
              <div>
                <h2 className="text-white text-lg font-bold">Signal Generation Strategy</h2>
                <p className="text-slate-400">Edit the Python logic used to generate signals.</p>
              </div>
              <Space>
                <Button onClick={() => setPythonScript(DEFAULT_PYTHON_SCRIPT)}>Reset Default</Button>
                <Button type="primary" icon={<SaveOutlined />} onClick={handleSaveConfig} disabled={!isConfigChanged}>
                  Save Strategy
                </Button>
              </Space>
            </div>
            <Card className="flex-1 flex flex-col !bg-[#1e1e1e] !border-slate-800 !p-0 overflow-hidden font-mono" bodyStyle={{ padding: 0, height: '100%' }}>
              <div className="flex items-center px-4 py-2 bg-[#2d2d2d] border-b border-[#3e3e3e] text-slate-400 text-xs gap-4">
                <span>strategy.py</span>
                <span>Python 3.9</span>
              </div>
              <TextArea
                value={pythonScript}
                onChange={(e) => {
                  setPythonScript(e.target.value);
                  setIsConfigChanged(true);
                }}
                className="!bg-transparent !text-slate-300 !border-0 flex-1 !resize-none p-4 font-mono text-sm leading-relaxed focus:shadow-none"
                spellCheck={false}
              />
            </Card>
          </div>
        )}

        {/* VIEW 4: SUBSCRIBERS (Admin Only) */}
        {isAdmin && activeTab === 'subscribers' && (
          <div className="h-full overflow-y-auto p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-white text-lg font-bold">Signal Subscribers</h2>
              <Button type="primary">Add Subscriber</Button>
            </div>

            <Table
              dataSource={subscribers}
              rowKey="id"
              columns={[
                { title: 'Name', dataIndex: 'name', key: 'name', render: text => <span className="text-white">{text}</span> },
                { title: 'Email', dataIndex: 'email', key: 'email' },
                { title: 'Plan', dataIndex: 'plan', key: 'plan', render: plan => <Tag color="gold">{plan}</Tag> },
                { title: 'Joined', dataIndex: 'joined', key: 'joined' },
                { title: 'Status', dataIndex: 'status', key: 'status', render: status => <Badge status={status === 'active' ? 'success' : 'error'} text={status} /> },
                { title: 'Actions', key: 'action', render: () => <Button size="small">Manage</Button> }
              ]}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default SignalsPage;
