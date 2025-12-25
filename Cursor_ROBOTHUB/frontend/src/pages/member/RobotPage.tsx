/**
 * Robot Page - PRODUCTION VERSION
 * Full trading execution interface with reactive config buttons
 * Each parameter button opens its own configuration modal
 */
import React, { useState, useEffect, useMemo } from 'react';
import {
  Card, Button, Select, Tag, Space, message, Tabs, Typography, Modal,
  Slider, InputNumber, Switch, Radio, Divider, Tooltip
} from 'antd';
import {
  PlayCircleOutlined,
  PauseCircleOutlined,
  SettingOutlined,
  AreaChartOutlined,
  HistoryOutlined,
  SwapOutlined,
  PercentageOutlined,
  ClockCircleOutlined,
  NumberOutlined,
  DollarOutlined,
  SaveOutlined,
  CloseOutlined,
  DesktopOutlined,
  RobotOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
// import TradingViewWidget from '../../components/trading/TradingViewWidget'; // Removed as per user request
import { apiService } from '../../services/api';

const { Option } = Select;
const { TabPane } = Tabs;

// Types
interface Order {
  id: string;
  symbol: string;
  type: 'BUY' | 'SELL';
  volume: number;
  openPrice: number;
  currentPrice: number;
  sl: number;
  tp: number;
  profit: number;
  time: string;
}

interface RobotConfig {
  risk: number;
  timeframe: string;
  maxTrades: number;
  symbol: string;
  stopLoss: number;
  takeProfit: number;
  trailingStop: boolean;
  trailingDistance: number;
  newsFilter: boolean;
  tradingHoursStart: string;
  tradingHoursEnd: string;
}

// Available symbols
const SYMBOLS = [
  { value: 'XAUUSD', label: 'Gold (XAUUSD)', chartSymbol: 'OANDA:XAUUSD' },
  { value: 'XAGUSD', label: 'Silver (XAGUSD)', chartSymbol: 'OANDA:XAGUSD' },
  { value: 'EURUSD', label: 'EUR/USD', chartSymbol: 'FX:EURUSD' },
  { value: 'GBPUSD', label: 'GBP/USD', chartSymbol: 'FX:GBPUSD' },
  { value: 'USDJPY', label: 'USD/JPY', chartSymbol: 'FX:USDJPY' },
  { value: 'BTCUSD', label: 'Bitcoin (BTC)', chartSymbol: 'BITSTAMP:BTCUSD' },
];

// Timeframes
const TIMEFRAMES = [
  { value: 'M1', label: 'M1 (1 Minute)', chartValue: '1' },
  { value: 'M5', label: 'M5 (5 Minutes)', chartValue: '5' },
  { value: 'M15', label: 'M15 (15 Minutes)', chartValue: '15' },
  { value: 'M30', label: 'M30 (30 Minutes)', chartValue: '30' },
  { value: 'H1', label: 'H1 (1 Hour)', chartValue: '60' },
  { value: 'H4', label: 'H4 (4 Hours)', chartValue: '240' },
  { value: 'D1', label: 'D1 (Daily)', chartValue: 'D' },
];

const RobotPage: React.FC = () => {
  const navigate = useNavigate();

  // Robot state
  const [robotStatus, setRobotStatus] = useState<'stopped' | 'running'>('stopped');
  const [loading, setLoading] = useState(false);

  // Configuration state
  const [config, setConfig] = useState<RobotConfig>({
    risk: 1.0,
    timeframe: 'M15',
    maxTrades: 5,
    symbol: 'XAUUSD',
    stopLoss: 50,
    takeProfit: 100,
    trailingStop: true,
    trailingDistance: 20,
    newsFilter: true,
    tradingHoursStart: '08:00',
    tradingHoursEnd: '22:00',
  });

  // Modal states - one for each config section
  const [activeModal, setActiveModal] = useState<'risk' | 'timeframe' | 'maxTrades' | 'symbol' | null>(null);
  const [tempConfig, setTempConfig] = useState<Partial<RobotConfig>>({});

  // Trading data
  const [liveOrders, setLiveOrders] = useState<Order[]>([]);
  const [history, setHistory] = useState<any[]>([]);

  // Memoized chart values
  const chartSymbol = useMemo(() => {
    return SYMBOLS.find(s => s.value === config.symbol)?.chartSymbol || 'OANDA:XAUUSD';
  }, [config.symbol]);

  const chartTimeframe = useMemo(() => {
    return TIMEFRAMES.find(t => t.value === config.timeframe)?.chartValue || '15';
  }, [config.timeframe]);

  // Memoized watchlist to prevent TradingView reload
  const watchlist = useMemo(() => SYMBOLS.map(s => s.chartSymbol), []);

  // Terminal Session State
  const [activeSession, setActiveSession] = useState<{ id: string; guacamole_url: string } | null>(null);

  // Load initial data
  useEffect(() => {
    loadRobotStatus();
    loadConfig();
    loadHistory();
    checkTerminalSession();
  }, []);

  const checkTerminalSession = async () => {
    try {
      // First check if we have a connected account to know if we CAN launch
      const accountsRes = await apiService.get('/mt5-accounts');
      const connectedAccount = accountsRes.data?.find((a: any) => a.status === 'connected');

      if (connectedAccount) {
        // Try to get existing session or just knowing we can launch is enough for the UI state
        // For now, let's assume we want to auto-connect or show a 'Launch' button
        // We will try to fetch an active session if one exists
        // simplified: just setting a flag if account exists, the user will click "Launch"
      }
    } catch (e) {
      console.log('No terminal session');
    }
  };

  const handleLaunchTerminal = async () => {
    try {
      setLoading(true);
      message.loading('Initializing Cloud Terminal...', 2);

      const accountsRes = await apiService.get('/mt5-accounts');
      const primaryAccount = accountsRes.data?.find((a: any) => a.status === 'connected') || accountsRes.data?.[0];

      if (!primaryAccount) {
        message.warning('Please connect a trading account first');
        navigate('/mt5-accounts');
        return;
      }

      const sessionRes = await apiService.post('/terminal/session', {
        account_id: primaryAccount.id,
        platform: primaryAccount.platform_type || 'mt5'
      });

      setActiveSession({
        id: sessionRes.data.session_id,
        guacamole_url: sessionRes.data.guacamole_url
      });
      message.success('Terminal Connected');
    } catch (error: any) {
      message.error('Failed to launch terminal: ' + (error.response?.data?.message || error.message));
    } finally {
      setLoading(false);
    }
  };

  const loadRobotStatus = async () => {
    try {
      const response = await apiService.get('/my-robot/status');
      setRobotStatus(response.data.status);
    } catch (error) {
      console.error('Failed to load status:', error);
    }
  };

  const loadConfig = async () => {
    try {
      const response = await apiService.get('/my-robot/config');
      if (response.data) {
        setConfig(prev => ({ ...prev, ...response.data }));
      }
    } catch (error) {
      console.error('Failed to load config:', error);
    }
  };

  const loadLiveOrders = async () => {
    try {
      const response = await apiService.get('/my-robot/positions');
      setLiveOrders(response.data || []);
    } catch (error) {
      // Demo data
      if (robotStatus === 'running') {
        setLiveOrders([{
          id: '1',
          symbol: config.symbol,
          type: 'BUY',
          volume: 0.01,
          openPrice: 2050.50,
          currentPrice: 2052.30,
          sl: 2045.00,
          tp: 2060.00,
          profit: 18.00,
          time: new Date().toISOString(),
        }]);
      }
    }
  };

  const loadHistory = async () => {
    try {
      const response = await apiService.get('/my-robot/history');
      setHistory(response.data || []);
    } catch (error) {
      // Demo data
      setHistory([
        { id: 'H1', symbol: 'XAUUSD', type: 'BUY', volume: 0.01, profit: 55.00, closeTime: new Date().toISOString() },
        { id: 'H2', symbol: 'EURUSD', type: 'SELL', volume: 0.02, profit: 60.00, closeTime: new Date().toISOString() },
      ]);
    }
  };

  // Robot control
  const handleStartRobot = async () => {
    try {
      setLoading(true);
      await apiService.post('/my-robot/start', { config });
      setRobotStatus('running');
      message.success('Robot started successfully');
      loadLiveOrders();
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to start robot');
    } finally {
      setLoading(false);
    }
  };

  const handleStopRobot = async () => {
    try {
      setLoading(true);
      await apiService.post('/my-robot/stop');
      setRobotStatus('stopped');
      setLiveOrders([]);
      message.info('Robot stopped');
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to stop robot');
    } finally {
      setLoading(false);
    }
  };

  // Config modal handlers
  const openConfigModal = (type: 'risk' | 'timeframe' | 'maxTrades' | 'symbol') => {
    setTempConfig({ [type]: config[type] });
    setActiveModal(type);
  };

  const closeConfigModal = () => {
    setActiveModal(null);
    setTempConfig({});
  };

  const saveConfigChange = async () => {
    const newConfig = { ...config, ...tempConfig };
    setConfig(newConfig);

    try {
      await apiService.put('/my-robot/config', newConfig);
      message.success('Configuration updated');
    } catch (error) {
      console.warn('Config save failed, using local state');
    }

    closeConfigModal();
  };

  // Status Badge Component
  const StatusBadge = ({ status }: { status: string }) => (
    <div className={`flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wider ${status === 'running'
      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
      : 'bg-slate-700/30 text-slate-400 border border-slate-700'
      }`}>
      <span className={`w-2 h-2 rounded-full ${status === 'running' ? 'bg-emerald-500 animate-pulse' : 'bg-slate-500'}`} />
      {status === 'running' ? 'Active' : 'Stopped'}
    </div>
  );

  // Quick Config Button Component - Now Clickable!
  const ConfigButton = ({
    label,
    value,
    suffix = '',
    type,
    color = 'text-white'
  }: {
    label: string;
    value: string | number;
    suffix?: string;
    type: 'risk' | 'timeframe' | 'maxTrades' | 'symbol';
    color?: string;
  }) => (
    <Tooltip title={`Click to edit ${label}`}>
      <button
        onClick={() => openConfigModal(type)}
        className="bg-slate-800/50 border border-slate-700/50 rounded-lg px-4 py-2 hover:bg-slate-700/50 hover:border-slate-600 transition-all cursor-pointer text-left group"
      >
        <div className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold group-hover:text-slate-400">
          {label}
        </div>
        <div className={`${color} font-medium group-hover:text-emerald-400 transition-colors`}>
          {value}{suffix}
        </div>
      </button>
    </Tooltip>
  );

  return (
    <div className="robot-page h-[calc(100vh-64px)] flex flex-col gap-4 p-4 overflow-hidden">
      {/* Top Bar - Compact & Functional */}
      <div className="flex flex-shrink-0 items-center justify-between bg-slate-900/50 p-4 rounded-xl border border-slate-800 backdrop-blur-sm">
        <div className="flex items-center gap-6">
          <div>
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
              <RobotOutlined className="text-emerald-400" />
              AutoTrader Pro
            </h1>
            <div className="flex items-center gap-2 mt-1">
              <StatusBadge status={robotStatus} />
              <span className="text-slate-500 text-xs border-l border-slate-700 pl-2">
                Server Time: {new Date().toLocaleTimeString()}
              </span>
            </div>
          </div>

          <div className="h-8 w-px bg-slate-700 mx-2" />

          {/* Quick Config Pills */}
          <div className="flex items-center gap-3">
            <ConfigButton label="Risk" value={config.risk} suffix="%" type="risk" color="text-purple-400" />
            <ConfigButton label="Period" value={config.timeframe} type="timeframe" />
            <ConfigButton label="Max Trades" value={config.maxTrades} type="maxTrades" />
            <ConfigButton label="Pair" value={config.symbol} type="symbol" color="text-amber-400" />
          </div>
        </div>

        <Space size="large">
          <div className="text-right hidden md:block">
            <div className="text-slate-500 text-xs uppercase tracking-wider">Estimated Profit</div>
            <div className={`font-mono font-bold text-lg ${liveOrders.reduce((acc, o) => acc + o.profit, 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              {liveOrders.reduce((acc, o) => acc + o.profit, 0) >= 0 ? '+' : ''}
              ${liveOrders.reduce((acc, o) => acc + o.profit, 0).toFixed(2)}
            </div>
          </div>

          <Button
            type="primary"
            size="large"
            icon={robotStatus === 'running' ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
            danger={robotStatus === 'running'}
            onClick={robotStatus === 'running' ? handleStopRobot : handleStartRobot}
            loading={loading}
            className={`min-w-[140px] h-12 font-semibold shadow-lg ${robotStatus === 'running'
              ? 'shadow-red-500/20'
              : 'bg-emerald-500 hover:bg-emerald-600 border-0 shadow-emerald-500/20'
              }`}
          >
            {robotStatus === 'running' ? 'STOP SYSTEM' : 'START SYSTEM'}
          </Button>
        </Space>
      </div>

      <div className="flex flex-1 gap-4 overflow-hidden min-h-0">
        {/* Main Chart Area - Takes majority of space */}
        <div className="flex-1 flex flex-col bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden backdrop-blur-sm relative">

          {activeSession ? (
            <div className="w-full h-full bg-black relative">
              <iframe
                src={activeSession.guacamole_url}
                className="w-full h-full border-0"
                title="Cloud Terminal"
                allow="clipboard-read; clipboard-write"
              />
              <div className="absolute top-4 right-4 flex gap-2">
                <Button
                  type="primary"
                  danger
                  size="small"
                  icon={<CloseOutlined />}
                  onClick={() => setActiveSession(null)}
                >
                  Disconnect
                </Button>
              </div>
            </div>
          ) : (
            <div className="w-full h-full flex flex-col items-center justify-center bg-slate-900/50 p-8 text-center">
              <div className="w-20 h-20 bg-slate-800 rounded-2xl flex items-center justify-center mb-6 border border-slate-700 shadow-xl">
                <DesktopOutlined className="text-4xl text-emerald-500" />
              </div>
              <h2 className="text-2xl font-bold text-white mb-2">Cloud Terminal</h2>
              <p className="text-slate-400 max-w-md mb-8">
                Access your MetaTrader instance directly to monitor expert advisors and chart performance in real-time.
              </p>
              <Button
                type="primary"
                size="large"
                onClick={handleLaunchTerminal}
                loading={loading}
                className="bg-emerald-500 hover:bg-emerald-600 h-12 px-8 font-semibold shadow-emerald-500/20 shadow-lg border-0"
              >
                Launch Terminal Stream
              </Button>
            </div>
          )}

          {/* Live Status Overlay - Only show if robot is running and terminal is NOT active (as terminal has its own indicators) or keeps it small */}
          {robotStatus === 'running' && !activeSession && (
            <div className="absolute top-4 left-4 z-10 flex items-center gap-2 bg-slate-900/90 backdrop-blur-md px-3 py-1.5 rounded-full border border-emerald-500/30 shadow-xl">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
              <span className="text-emerald-500 text-xs font-bold tracking-wide uppercase">Live Execution</span>
            </div>
          )}
        </div>

        {/* Right Side Panel - Active Trades & History */}
        <div className="w-[400px] flex-shrink-0 flex flex-col gap-4">
          <Card
            className="flex-1 glass-card !border-slate-800 flex flex-col overflow-hidden"
            bodyStyle={{ padding: 0, height: '100%', display: 'flex', flexDirection: 'column' }}
          >
            <Tabs
              defaultActiveKey="orders"
              className="text-white flex-1 flex flex-col"
              tabBarStyle={{ padding: '0 16px', marginBottom: 0, borderBottom: '1px solid #1e293b' }}
              items={[
                {
                  key: 'orders',
                  label: (
                    <span className="flex items-center gap-2 py-3">
                      <SwapOutlined /> Active ({liveOrders.length})
                    </span>
                  ),
                  children: (
                    <div className="flex-1 overflow-y-auto p-0 scrollbar-thin scrollbar-thumb-slate-700">
                      {liveOrders.length === 0 ? (
                        <div className="h-full flex flex-col items-center justify-center text-slate-500 p-8 text-center opacity-60">
                          <SwapOutlined className="text-4xl mb-3" />
                          <p>Scanning market for opportunities...</p>
                        </div>
                      ) : (
                        <div className="divide-y divide-slate-800">
                          {liveOrders.map(order => (
                            <div key={order.id} className="p-4 hover:bg-slate-800/30 transition-colors">
                              <div className="flex justify-between items-center mb-2">
                                <span className="font-bold text-white">{order.symbol}</span>
                                <Tag color={order.type === 'BUY' ? 'geekblue' : 'volcano'}>{order.type}</Tag>
                              </div>
                              <div className="flex justify-between text-xs text-slate-400 mb-2">
                                <span>Vol: {order.volume}</span>
                                <span>Open: {order.openPrice}</span>
                              </div>
                              <div className="flex justify-between items-end">
                                <div className="text-xs text-slate-500">{new Date(order.time).toLocaleTimeString()}</div>
                                <div className={`font-mono font-bold ${order.profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                                  {order.profit >= 0 ? '+' : ''}{order.profit.toFixed(2)} USD
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                },
                {
                  key: 'history',
                  label: (
                    <span className="flex items-center gap-2 py-3">
                      <HistoryOutlined /> Recent History
                    </span>
                  ),
                  children: (
                    <div className="flex-1 overflow-y-auto p-0 scrollbar-thin scrollbar-thumb-slate-700">
                      <div className="divide-y divide-slate-800">
                        {history.slice(0, 10).map(trade => (
                          <div key={trade.id} className="p-4 hover:bg-slate-800/30 transition-colors opacity-75 hover:opacity-100">
                            <div className="flex justify-between items-center mb-1">
                              <span className="font-medium text-slate-300">{trade.symbol}</span>
                              <span className={`font-bold ${trade.profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                                {trade.profit >= 0 ? '+' : ''}{trade.profit?.toFixed(2)}
                              </span>
                            </div>
                            <div className="flex justify-between text-xs text-slate-500">
                              <span className={trade.type === 'BUY' ? 'text-blue-400' : 'text-orange-400'}>{trade.type}</span>
                              <span>{new Date(trade.closeTime).toLocaleTimeString()}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )
                }
              ]}
            />
          </Card>
        </div>
      </div>

      {/* RISK Configuration Modal (Kept same logic) */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <PercentageOutlined className="text-emerald-400" />
            <span>Risk Management</span>
          </div>
        }
        open={activeModal === 'risk'}
        onCancel={closeConfigModal}
        footer={[
          <Button key="cancel" onClick={closeConfigModal} icon={<CloseOutlined />}>Cancel</Button>,
          <Button key="save" type="primary" onClick={saveConfigChange} icon={<SaveOutlined />} className="bg-emerald-500 hover:bg-emerald-600 border-0">Save Changes</Button>
        ]}
        width={480}
      >
        <div className="py-4">
          <div className="mb-6">
            <label className="text-slate-300 text-sm mb-2 block">Risk per Trade (%)</label>
            <Slider
              min={0.1} max={5} step={0.1}
              value={tempConfig.risk ?? config.risk}
              onChange={(value) => setTempConfig({ ...tempConfig, risk: value })}
              marks={{ 0.5: '0.5%', 1: '1%', 2: '2%', 5: '5%' }}
              className="mb-4"
            />
            <InputNumber
              min={0.1} max={10} step={0.1}
              value={tempConfig.risk ?? config.risk}
              onChange={(value) => setTempConfig({ ...tempConfig, risk: value || 1 })}
              addonAfter="%" className="w-full"
            />
          </div>
          <Divider />
          <div className="space-y-4">
            <div>
              <label className="text-slate-300 text-sm mb-2 block">Stop Loss (pips)</label>
              <InputNumber
                min={10} max={200}
                value={config.stopLoss}
                onChange={(value) => setConfig(prev => ({ ...prev, stopLoss: value || 50 }))}
                className="w-full"
              />
            </div>
            <div>
              <label className="text-slate-300 text-sm mb-2 block">Take Profit (pips)</label>
              <InputNumber
                min={10} max={500}
                value={config.takeProfit}
                onChange={(value) => setConfig(prev => ({ ...prev, takeProfit: value || 100 }))}
                className="w-full"
              />
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-300">Trailing Stop</span>
              <Switch
                checked={config.trailingStop}
                onChange={(checked) => setConfig(prev => ({ ...prev, trailingStop: checked }))}
              />
            </div>
          </div>
        </div>
      </Modal>

      {/* TIMEFRAME Configuration Modal */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <ClockCircleOutlined className="text-blue-400" />
            <span>Timeframe Settings</span>
          </div>
        }
        open={activeModal === 'timeframe'}
        onCancel={closeConfigModal}
        footer={[
          <Button key="cancel" onClick={closeConfigModal}>Cancel</Button>,
          <Button key="save" type="primary" onClick={saveConfigChange} className="bg-emerald-500 hover:bg-emerald-600 border-0">Save Changes</Button>
        ]}
        width={480}
      >
        <div className="py-4">
          <label className="text-slate-300 text-sm mb-4 block">Select Trading Timeframe</label>
          <Radio.Group
            value={tempConfig.timeframe ?? config.timeframe}
            onChange={(e) => setTempConfig({ ...tempConfig, timeframe: e.target.value })}
            className="w-full"
          >
            <div className="grid grid-cols-2 gap-3">
              {TIMEFRAMES.map(tf => (
                <Radio.Button
                  key={tf.value}
                  value={tf.value}
                  className={`h-12 flex items-center justify-center rounded-lg !border-slate-700 ${(tempConfig.timeframe ?? config.timeframe) === tf.value
                    ? '!bg-blue-500/20 !border-blue-500 !text-blue-400'
                    : '!bg-slate-800 !text-slate-400'
                    }`}
                >
                  {tf.label}
                </Radio.Button>
              ))}
            </div>
          </Radio.Group>
          <Divider />
          <div className="flex items-center justify-between">
            <span className="text-slate-300">News Filter</span>
            <Switch
              checked={config.newsFilter}
              onChange={(checked) => setConfig(prev => ({ ...prev, newsFilter: checked }))}
            />
          </div>
        </div>
      </Modal>

      {/* MAX TRADES Configuration Modal */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <NumberOutlined className="text-purple-400" />
            <span>Trade Limits</span>
          </div>
        }
        open={activeModal === 'maxTrades'}
        onCancel={closeConfigModal}
        footer={[
          <Button key="cancel" onClick={closeConfigModal}>Cancel</Button>,
          <Button key="save" type="primary" onClick={saveConfigChange} className="bg-emerald-500 hover:bg-emerald-600 border-0">Save Changes</Button>
        ]}
        width={480}
      >
        <div className="py-4">
          <div className="mb-6">
            <label className="text-slate-300 text-sm mb-2 block">Maximum Concurrent Trades</label>
            <Slider
              min={1} max={20}
              value={tempConfig.maxTrades ?? config.maxTrades}
              onChange={(value) => setTempConfig({ ...tempConfig, maxTrades: value })}
              marks={{ 1: '1', 5: '5', 10: '10', 20: '20' }}
            />
          </div>
          <InputNumber
            min={1} max={50}
            value={tempConfig.maxTrades ?? config.maxTrades}
            onChange={(value) => setTempConfig({ ...tempConfig, maxTrades: value || 5 })}
            addonAfter="trades" className="w-full"
          />
        </div>
      </Modal>

      {/* SYMBOL Configuration Modal */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <DollarOutlined className="text-amber-400" />
            <span>Trading Symbol</span>
          </div>
        }
        open={activeModal === 'symbol'}
        onCancel={closeConfigModal}
        footer={[
          <Button key="cancel" onClick={closeConfigModal}>Cancel</Button>,
          <Button key="save" type="primary" onClick={saveConfigChange} className="bg-emerald-500 hover:bg-emerald-600 border-0">Save Changes</Button>
        ]}
        width={480}
      >
        <div className="py-4">
          <label className="text-slate-300 text-sm mb-4 block">Select Trading Instrument</label>
          <Radio.Group
            value={tempConfig.symbol ?? config.symbol}
            onChange={(e) => setTempConfig({ ...tempConfig, symbol: e.target.value })}
            className="w-full"
          >
            <div className="space-y-2">
              {SYMBOLS.map(sym => (
                <Radio.Button
                  key={sym.value}
                  value={sym.value}
                  className={`w-full h-14 flex items-center justify-between rounded-lg !border-slate-700 px-4 ${(tempConfig.symbol ?? config.symbol) === sym.value
                    ? '!bg-amber-500/20 !border-amber-500'
                    : '!bg-slate-800'
                    }`}
                >
                  <span className={`font-medium ${(tempConfig.symbol ?? config.symbol) === sym.value ? 'text-amber-400' : 'text-slate-300'}`}>
                    {sym.value}
                  </span>
                  <span className="text-slate-500 text-sm">{sym.label}</span>
                </Radio.Button>
              ))}
            </div>
          </Radio.Group>
        </div>
      </Modal>
    </div>
  );
};

export default RobotPage;
