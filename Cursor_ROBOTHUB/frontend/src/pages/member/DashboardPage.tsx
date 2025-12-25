/**
 * Dashboard Page
 * Main member dashboard with stats and quick actions
 */
import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Typography, Button, Tag, Progress, Space } from 'antd';
import {
  DollarOutlined,
  RiseOutlined,
  RobotOutlined,
  SignalFilled,
  ThunderboltOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
  PlayCircleOutlined,
  StopOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { useWebSocket } from '../../hooks/useWebSocket';
import { useCapabilities } from '../../hooks/useCapabilities';

const { Title, Text } = Typography;

interface DashboardStats {
  balance: number;
  equity: number;
  todayPnL: number;
  todayPnLPercent: number;
  openTrades: number;
  todayTrades: number;
  winRate: number;
  robotStatus: string;
}

const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { hasCapability } = useCapabilities();
  const { isConnected } = useWebSocket();

  const [stats, setStats] = useState<DashboardStats>({
    balance: 25847.50,
    equity: 26150.75,
    todayPnL: 847.25,
    todayPnLPercent: 3.4,
    openTrades: 3,
    todayTrades: 12,
    winRate: 68,
    robotStatus: 'running',
  });

  const [chartData] = useState([
    { date: '09:00', pnl: 0 },
    { date: '10:00', pnl: 120 },
    { date: '11:00', pnl: 280 },
    { date: '12:00', pnl: 350 },
    { date: '13:00', pnl: 420 },
    { date: '14:00', pnl: 580 },
    { date: '15:00', pnl: 720 },
    { date: '16:00', pnl: 847 },
  ]);

  const handleRobotAction = (action: 'start' | 'stop') => {
    setStats(prev => ({
      ...prev,
      robotStatus: action === 'start' ? 'running' : 'stopped',
    }));
  };

  const quickActions = [
    { label: 'Signals', icon: <SignalFilled />, route: '/signals', color: 'text-blue-400' },
    { label: 'Robot Config', icon: <RobotOutlined />, route: '/robot', color: 'text-emerald-400' },
    { label: 'Trading Terminal', icon: <ThunderboltOutlined />, route: '/terminal', color: 'text-purple-400' },
    { label: 'Settings', icon: <SettingOutlined />, route: '/settings', color: 'text-slate-400' },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1">Dashboard</Title>
          <Text className="text-slate-400">
            Welcome back! Here's your trading overview.
          </Text>
        </div>
        <Space>
          <div className="glass-card px-4 py-2 rounded-full flex items-center gap-2">
            <div className={`w-2.5 h-2.5 rounded-full ${isConnected ? 'bg-emerald-500 animate-pulse' : 'bg-yellow-500'}`} />
            <span className="text-xs font-medium text-slate-300 uppercase tracking-wide">
              {isConnected ? 'System Online' : 'Connecting'}
            </span>
          </div>
        </Space>
      </div>

      {/* Stats Cards */}
      <Row gutter={[20, 20]}>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 rounded-2xl h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10">
              <DollarOutlined className="text-6xl text-emerald-400" />
            </div>
            <div className="relative z-10">
              <Text className="text-slate-400 block mb-1">Account Balance</Text>
              <div className="text-3xl font-bold text-white mb-2">
                ${stats.balance.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </div>
              <div className="flex items-center gap-1 text-xs text-emerald-400">
                <ArrowUpOutlined /> <span>+2.4% this week</span>
              </div>
            </div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 rounded-2xl h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10">
              <RiseOutlined className="text-6xl text-blue-400" />
            </div>
            <div className="relative z-10">
              <Text className="text-slate-400 block mb-1">Today's P&L</Text>
              <div className={`text-3xl font-bold mb-2 ${stats.todayPnL >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                {stats.todayPnL >= 0 ? '+' : ''}${stats.todayPnL.toLocaleString(undefined, { minimumFractionDigits: 2 })}
              </div>
              <div className={`flex items-center gap-1 text-xs ${stats.todayPnL >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                {stats.todayPnL >= 0 ? <ArrowUpOutlined /> : <ArrowDownOutlined />}
                <span>{stats.todayPnLPercent}% today</span>
              </div>
            </div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 rounded-2xl h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10">
              <ThunderboltOutlined className="text-6xl text-amber-400" />
            </div>
            <div className="relative z-10">
              <Text className="text-slate-400 block mb-1">Open Trades</Text>
              <div className="text-3xl font-bold text-white mb-2">{stats.openTrades}</div>
              <div className="flex items-center gap-1 text-xs text-amber-400">
                <span>{stats.todayTrades} executed today</span>
              </div>
            </div>
          </div>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <div className="glass-card p-6 rounded-2xl h-full relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10">
              <RobotOutlined className="text-6xl text-purple-400" />
            </div>
            <div className="relative z-10">
              <Text className="text-slate-400 block mb-1">Win Rate</Text>
              <div className="text-3xl font-bold text-white mb-2">{stats.winRate}%</div>
              <Progress
                percent={stats.winRate}
                showInfo={false}
                strokeColor={{ '0%': '#a855f7', '100%': '#d8b4fe' }}
                trailColor="rgba(255,255,255,0.1)"
                size="small"
              />
            </div>
          </div>
        </Col>
      </Row>

      {/* Performance Chart */}
      <Row gutter={[24, 24]}>
        <Col span={24}>
          <div className="glass-card p-6 rounded-2xl">
            <div className="flex items-center justify-between mb-6">
              <div>
                <Title level={4} className="!text-white !mb-1">Live Profit Performance</Title>
                <Text className="text-slate-400 text-sm">Real-time P&L tracking</Text>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse" />
                <Text className="text-xs text-emerald-400 uppercase tracking-widest">Live</Text>
              </div>
            </div>
            <div className="h-[300px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="colorPnL" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" stroke="#475569" tick={{ fill: '#64748b' }} />
                  <YAxis stroke="#475569" tick={{ fill: '#64748b' }} tickFormatter={(v) => `$${v}`} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(15, 23, 42, 0.9)',
                      borderColor: '#1e293b',
                      borderRadius: '12px',
                      color: '#fff',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="pnl"
                    stroke="#10b981"
                    strokeWidth={3}
                    fillOpacity={1}
                    fill="url(#colorPnL)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </Col>
      </Row>

      {/* Robot Status & Quick Actions */}
      <Row gutter={[24, 24]}>
        <Col xs={24} lg={12}>
          <div className="glass-card p-6 rounded-2xl h-full">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <RobotOutlined className="text-emerald-400 text-xl" />
                <Text className="text-white font-semibold text-lg">Trading Robot</Text>
              </div>
              <Tag color={stats.robotStatus === 'running' ? 'green' : 'default'}>
                {stats.robotStatus.toUpperCase()}
              </Tag>
            </div>
            <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-700/50 mb-4">
              <div className="flex items-center justify-between mb-4">
                <Text className="text-slate-400">Status</Text>
                <div className="flex items-center gap-2">
                  <div className={`w-2.5 h-2.5 rounded-full ${stats.robotStatus === 'running' ? 'bg-emerald-500 animate-pulse' : 'bg-slate-500'}`} />
                  <Text className="text-white capitalize font-medium">{stats.robotStatus}</Text>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-slate-800/50 p-3 rounded-lg text-center">
                  <div className="text-slate-500 text-xs uppercase mb-1">Today's Trades</div>
                  <div className="text-white font-bold text-lg">{stats.todayTrades}</div>
                </div>
                <div className="bg-slate-800/50 p-3 rounded-lg text-center">
                  <div className="text-slate-500 text-xs uppercase mb-1">Open Positions</div>
                  <div className="text-white font-bold text-lg">{stats.openTrades}</div>
                </div>
              </div>
            </div>
            <div className="flex gap-3">
              {stats.robotStatus === 'running' ? (
                <Button
                  danger
                  icon={<StopOutlined />}
                  block
                  size="large"
                  onClick={() => handleRobotAction('stop')}
                  className="!rounded-xl"
                >
                  Stop Robot
                </Button>
              ) : (
                <Button
                  type="primary"
                  icon={<PlayCircleOutlined />}
                  block
                  size="large"
                  onClick={() => handleRobotAction('start')}
                  className="btn-liquid !rounded-xl"
                >
                  Start Robot
                </Button>
              )}
              <Button
                icon={<SettingOutlined />}
                size="large"
                onClick={() => navigate('/robot')}
                className="!bg-slate-800 !border-slate-700 !text-white !rounded-xl"
              >
                Configure
              </Button>
            </div>
          </div>
        </Col>
        <Col xs={24} lg={12}>
          <div className="glass-card p-6 rounded-2xl h-full">
            <Title level={4} className="!text-white !mb-4">Quick Actions</Title>
            <Row gutter={[16, 16]}>
              {quickActions.map((action, index) => (
                <Col span={12} key={index}>
                  <div
                    className="bg-slate-900/50 rounded-xl p-4 border border-slate-700/50 hover:border-emerald-500/30 cursor-pointer transition-all text-center group"
                    onClick={() => navigate(action.route)}
                  >
                    <div className={`text-2xl mb-2 ${action.color} group-hover:scale-110 transition-transform`}>
                      {action.icon}
                    </div>
                    <div className="text-slate-300 font-medium group-hover:text-white transition-colors">
                      {action.label}
                    </div>
                  </div>
                </Col>
              ))}
            </Row>
          </div>
        </Col>
      </Row>
    </div>
  );
};

export default DashboardPage;
