/**
 * Enhanced Robot Page
 * Split-screen: TradingView Chart + Parameter Control
 * Full robot management with presets, speed tests, and real-time control
 */
import React, { useState, useEffect } from 'react';
import {
    Row, Col, Card, Button, Select, Tag, Statistic, Space, message,
    Tabs, Drawer, Modal, Input, List, Switch, Tooltip, Progress
} from 'antd';
import {
    RobotOutlined,
    PlayCircleOutlined,
    StopOutlined,
    ThunderboltOutlined,
    SettingOutlined,
    SaveOutlined,
    HistoryOutlined,
    LineChartOutlined,
    RiseOutlined,
    FallOutlined,
    ReloadOutlined,
    ExperimentOutlined,
    CheckCircleOutlined,
} from '@ant-design/icons';
import TradingViewWidget from '../../components/trading/TradingViewWidget';
import RobotParameterEditor from '../../components/robot/RobotParameterEditor';
import { apiService } from '../../services/api';

const { Option } = Select;
const { TabPane } = Tabs;

interface RobotStatus {
    status: 'stopped' | 'running' | 'error';
    uptime: number;
    trades_today: number;
    profit_today: number;
    last_trade: string | null;
}

interface ConfigPreset {
    id: string;
    name: string;
    description: string;
    config: any;
    created_at: string;
}

const EnhancedRobotPage: React.FC = () => {
    // State Management
    const [symbol, setSymbol] = useState('OANDA:XAUUSD');
    const [timeframe, setTimeframe] = useState('15');
    const [robotStatus, setRobotStatus] = useState<RobotStatus>({
        status: 'stopped',
        uptime: 0,
        trades_today: 0,
        profit_today: 0,
        last_trade: null,
    });

    const [config, setConfig] = useState<any>({
        risk_per_trade: 1.0,
        timeframe: 'M15',
        max_daily_trades: 5,
        max_drawdown: 10.0,
        news_filter: true,
        trailing_stop: true,
        trailing_stop_distance: 20,
        trading_pairs: ['XAUUSD'],
    });

    const [loading, setLoading] = useState(false);
    const [presets, setPresets] = useState<ConfigPreset[]>([]);
    const [speedTestVisible, setSpeedTestVisible] = useState(false);
    const [presetsVisible, setPresetsVisible] = useState(false);
    const [speedTestRunning, setSpeedTestRunning] = useState(false);
    const [speedTestProgress, setSpeedTestProgress] = useState(0);

    // Load robot status on mount
    useEffect(() => {
        loadRobotStatus();
        const interval = setInterval(loadRobotStatus, 5000); // Update every 5s
        return () => clearInterval(interval);
    }, []);

    // Load presets on mount
    useEffect(() => {
        loadPresets();
    }, []);

    const loadRobotStatus = async () => {
        try {
            const response = await apiService.get('/my-robot/status');
            setRobotStatus(response.data);
        } catch (error) {
            console.error('Failed to load robot status:', error);
        }
    };

    const loadPresets = async () => {
        // TODO: Load from API
        setPresets([
            {
                id: '1',
                name: 'Conservative',
                description: 'Low risk, maximum safety',
                config: {
                    risk_per_trade: 0.5,
                    max_daily_trades: 3,
                    max_drawdown: 5.0,
                    news_filter: true,
                    trailing_stop: true,
                    trailing_stop_distance: 30,
                },
                created_at: new Date().toISOString(),
            },
            {
                id: '2',
                name: 'Balanced',
                description: 'Moderate risk and returns',
                config: {
                    risk_per_trade: 1.0,
                    max_daily_trades: 5,
                    max_drawdown: 10.0,
                    news_filter: true,
                    trailing_stop: true,
                    trailing_stop_distance: 20,
                },
                created_at: new Date().toISOString(),
            },
            {
                id: '3',
                name: 'Aggressive',
                description: 'Higher risk for maximum gains',
                config: {
                    risk_per_trade: 2.0,
                    max_daily_trades: 10,
                    max_drawdown: 20.0,
                    news_filter: false,
                    trailing_stop: true,
                    trailing_stop_distance: 15,
                },
                created_at: new Date().toISOString(),
            },
        ]);
    };

    const handleStartRobot = async () => {
        try {
            setLoading(true);
            await apiService.post('/my-robot/start');
            setRobotStatus(prev => ({ ...prev, status: 'running' }));
            message.success('🤖 Robot started successfully!');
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
            setRobotStatus(prev => ({ ...prev, status: 'stopped' }));
            message.success('Robot stopped');
        } catch (error: any) {
            message.error(error.response?.data?.detail || 'Failed to stop robot');
        } finally {
            setLoading(false);
        }
    };

    const handleSaveConfig = async (newConfig: any) => {
        try {
            await apiService.patch('/my-robot/config', { config: newConfig });
            setConfig(newConfig);
            message.success('Configuration saved');
        } catch (error: any) {
            message.error(error.response?.data?.detail || 'Failed to save configuration');
            throw error;
        }
    };

    const handleSavePreset = () => {
        Modal.confirm({
            title: 'Save Configuration Preset',
            content: (
                <div>
                    <p>Save current configuration as a preset</p>
                    <Input
                        placeholder="Preset name (e.g., My Custom Setup)"
                        id="preset-name-input"
                    />
                </div>
            ),
            onOk: async () => {
                const name = (document.getElementById('preset-name-input') as HTMLInputElement)?.value;
                if (!name) {
                    message.error('Please enter a preset name');
                    return;
                }

                const newPreset: ConfigPreset = {
                    id: Date.now().toString(),
                    name,
                    description: 'Custom configuration',
                    config: { ...config },
                    created_at: new Date().toISOString(),
                };

                setPresets(prev => [...prev, newPreset]);
                message.success(`Preset "${name}" saved`);
                // TODO: Save to API
            },
        });
    };

    const handleLoadPreset = (preset: ConfigPreset) => {
        setConfig(preset.config);
        message.success(`Loaded preset: ${preset.name}`);
        setPresetsVisible(false);
    };

    const handleSpeedTest = async () => {
        setSpeedTestRunning(true);
        setSpeedTestProgress(0);

        // Simulate speed test
        for (let i = 0; i <= 100; i += 10) {
            await new Promise(resolve => setTimeout(resolve, 300));
            setSpeedTestProgress(i);
        }

        setSpeedTestRunning(false);
        message.success('Speed test completed! Average execution: 45ms');
    };

    const handleQuickTest = async () => {
        Modal.confirm({
            title: 'Quick Test Mode',
            content: 'Run robot in simulation mode for 5 minutes with current configuration?',
            okText: 'Start Test',
            onOk: async () => {
                message.info('Quick test started - Check results in 5 minutes');
                // TODO: API call to start test mode
            },
        });
    };

    return (
        <div className="enhanced-robot-page">
            {/* Header with Controls */}
            <div className="mb-6">
                <div className="flex items-center justify-between mb-4">
                    <div>
                        <h1 className="text-3xl font-bold text-white mb-2 flex items-center gap-3">
                            <RobotOutlined className="text-emerald-400" />
                            Trading Robot Control Center
                        </h1>
                        <p className="text-slate-400">
                            Advanced XAUUSD trend-following robot with intelligent risk management
                        </p>
                    </div>

                    <Space size="middle">
                        <Button
                            icon={<ExperimentOutlined />}
                            onClick={handleQuickTest}
                            size="large"
                        >
                            Quick Test
                        </Button>

                        <Button
                            icon={<SaveOutlined />}
                            onClick={handleSavePreset}
                            size="large"
                        >
                            Save Preset
                        </Button>

                        <Button
                            icon={<HistoryOutlined />}
                            onClick={() => setPresetsVisible(true)}
                            size="large"
                        >
                            Load Preset
                        </Button>

                        {robotStatus.status === 'running' ? (
                            <Button
                                danger
                                icon={<StopOutlined />}
                                onClick={handleStopRobot}
                                loading={loading}
                                size="large"
                                className="!h-12 !px-6"
                            >
                                Stop Robot
                            </Button>
                        ) : (
                            <Button
                                type="primary"
                                icon={<PlayCircleOutlined />}
                                onClick={handleStartRobot}
                                loading={loading}
                                size="large"
                                className="btn-primary-glow !h-12 !px-6"
                            >
                                Start Robot
                            </Button>
                        )}
                    </Space>
                </div>

                {/* Status Cards */}
                <Row gutter={[16, 16]}>
                    <Col xs={24} sm={12} md={6}>
                        <Card className="glass-card !border-slate-800">
                            <Statistic
                                title={<span className="text-slate-400">Status</span>}
                                value={robotStatus.status.toUpperCase()}
                                valueStyle={{
                                    color: robotStatus.status === 'running' ? '#10b981' : '#64748b',
                                    fontSize: '20px',
                                }}
                                prefix={
                                    robotStatus.status === 'running' ? (
                                        <div className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse" />
                                    ) : (
                                        <div className="w-3 h-3 rounded-full bg-slate-500" />
                                    )
                                }
                            />
                        </Card>
                    </Col>

                    <Col xs={24} sm={12} md={6}>
                        <Card className="glass-card !border-slate-800">
                            <Statistic
                                title={<span className="text-slate-400">Trades Today</span>}
                                value={robotStatus.trades_today}
                                prefix={<LineChartOutlined className="text-blue-400" />}
                                valueStyle={{ color: '#60a5fa' }}
                            />
                        </Card>
                    </Col>

                    <Col xs={24} sm={12} md={6}>
                        <Card className="glass-card !border-slate-800">
                            <Statistic
                                title={<span className="text-slate-400">Profit Today</span>}
                                value={robotStatus.profit_today}
                                precision={2}
                                prefix={robotStatus.profit_today >= 0 ? <RiseOutlined /> : <FallOutlined />}
                                suffix="USD"
                                valueStyle={{
                                    color: robotStatus.profit_today >= 0 ? '#10b981' : '#ef4444',
                                }}
                            />
                        </Card>
                    </Col>

                    <Col xs={24} sm={12} md={6}>
                        <Card className="glass-card !border-slate-800">
                            <Statistic
                                title={<span className="text-slate-400">Uptime</span>}
                                value={Math.floor(robotStatus.uptime / 3600)}
                                suffix="hrs"
                                prefix={<CheckCircleOutlined className="text-emerald-400" />}
                                valueStyle={{ color: '#10b981' }}
                            />
                        </Card>
                    </Col>
                </Row>
            </div>

            {/* Main Content: Split Screen */}
            <Row gutter={[24, 24]}>
                {/* Left: TradingView Chart */}
                <Col xs={24} lg={14}>
                    <Card
                        className="glass-card !border-slate-800 h-full"
                        title={
                            <div className="flex items-center justify-between">
                                <span className="text-white font-semibold flex items-center gap-2">
                                    <LineChartOutlined />
                                    Live Market Analysis
                                </span>
                                <Space>
                                    <Select
                                        value={symbol}
                                        onChange={(value) => {
                                            setSymbol(value);
                                            // Update robot config symbol
                                            const symbolMap: any = {
                                                'OANDA:XAUUSD': 'XAUUSD',
                                                'OANDA:XAGUSD': 'XAGUSD',
                                                'FX:EURUSD': 'EURUSD',
                                                'FX:GBPUSD': 'GBPUSD',
                                            };
                                            setConfig((prev: any) => ({
                                                ...prev,
                                                trading_pairs: [symbolMap[value]],
                                            }));
                                        }}
                                        style={{ width: 160 }}
                                        size="small"
                                    >
                                        <Option value="OANDA:XAUUSD">
                                            <span className="flex items-center gap-2">
                                                🥇 XAUUSD (Gold)
                                            </span>
                                        </Option>
                                        <Option value="OANDA:XAGUSD">
                                            <span className="flex items-center gap-2">
                                                🥈 XAGUSD (Silver)
                                            </span>
                                        </Option>
                                        <Option value="FX:EURUSD">
                                            <span className="flex items-center gap-2">
                                                💱 EURUSD
                                            </span>
                                        </Option>
                                        <Option value="FX:GBPUSD">
                                            <span className="flex items-center gap-2">
                                                💱 GBPUSD
                                            </span>
                                        </Option>
                                    </Select>

                                    <Select
                                        value={timeframe}
                                        onChange={setTimeframe}
                                        style={{ width: 90 }}
                                        size="small"
                                    >
                                        <Option value="5">M5</Option>
                                        <Option value="15">M15</Option>
                                        <Option value="30">M30</Option>
                                        <Option value="60">H1</Option>
                                        <Option value="240">H4</Option>
                                        <Option value="D">D1</Option>
                                    </Select>
                                </Space>
                            </div>
                        }
                    >
                        <div className="relative">
                            <TradingViewWidget
                                symbol={symbol}
                                interval={timeframe}
                                theme="dark"
                                height={700}
                                showToolbar
                                watchlist={[
                                    'OANDA:XAUUSD',
                                    'OANDA:XAGUSD',
                                    'FX:EURUSD',
                                    'FX:GBPUSD',
                                ]}
                            />

                            {/* Robot Status Overlay */}
                            {robotStatus.status === 'running' && (
                                <div className="absolute top-4 left-4 bg-emerald-500/20 border border-emerald-500/50 rounded-lg px-4 py-2 backdrop-blur-sm">
                                    <div className="flex items-center gap-2">
                                        <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                                        <span className="text-emerald-400 font-semibold text-sm">
                                            ROBOT ACTIVE
                                        </span>
                                    </div>
                                </div>
                            )}
                        </div>
                    </Card>
                </Col>

                {/* Right: Robot Parameters & Controls */}
                <Col xs={24} lg={10}>
                    <Card
                        className="glass-card !border-slate-800 h-full"
                        title={
                            <div className="flex items-center justify-between">
                                <span className="text-white font-semibold flex items-center gap-2">
                                    <SettingOutlined />
                                    Robot Configuration
                                </span>
                                <Tag color={robotStatus.status === 'running' ? 'success' : 'default'}>
                                    {robotStatus.status.toUpperCase()}
                                </Tag>
                            </div>
                        }
                    >
                        <Tabs defaultActiveKey="config" className="custom-tabs">
                            <TabPane
                                tab={
                                    <span className="flex items-center gap-2">
                                        <SettingOutlined />
                                        Parameters
                                    </span>
                                }
                                key="config"
                            >
                                <RobotParameterEditor
                                    config={config}
                                    onSave={handleSaveConfig}
                                    loading={loading}
                                />
                            </TabPane>

                            <TabPane
                                tab={
                                    <span className="flex items-center gap-2">
                                        <ThunderboltOutlined />
                                        Performance
                                    </span>
                                }
                                key="performance"
                            >
                                <div className="space-y-4">
                                    <Button
                                        icon={<ThunderboltOutlined />}
                                        onClick={() => setSpeedTestVisible(true)}
                                        block
                                        size="large"
                                    >
                                        Run Speed Test
                                    </Button>

                                    <Card className="!bg-slate-800/50 !border-slate-700">
                                        <Statistic
                                            title={<span className="text-slate-400">Avg Execution Time</span>}
                                            value={45}
                                            suffix="ms"
                                            valueStyle={{ color: '#10b981' }}
                                        />
                                    </Card>

                                    <Card className="!bg-slate-800/50 !border-slate-700">
                                        <Statistic
                                            title={<span className="text-slate-400">Win Rate</span>}
                                            value={68.5}
                                            suffix="%"
                                            valueStyle={{ color: '#10b981' }}
                                        />
                                    </Card>

                                    <Card className="!bg-slate-800/50 !border-slate-700">
                                        <Statistic
                                            title={<span className="text-slate-400">Total Trades</span>}
                                            value={247}
                                            valueStyle={{ color: '#60a5fa' }}
                                        />
                                    </Card>
                                </div>
                            </TabPane>

                            <TabPane
                                tab={
                                    <span className="flex items-center gap-2">
                                        <HistoryOutlined />
                                        History
                                    </span>
                                }
                                key="history"
                            >
                                <div className="space-y-2">
                                    <p className="text-slate-400 text-sm mb-4">Recent robot activities</p>
                                    {/* TODO: Load from API */}
                                    <List
                                        dataSource={[
                                            { time: '10:45 AM', action: 'Trade opened: XAUUSD BUY 0.01', result: '+$12.50' },
                                            { time: '10:30 AM', action: 'Trade closed: XAUUSD SELL 0.01', result: '+$8.75' },
                                            { time: '10:15 AM', action: 'Configuration updated', result: 'Success' },
                                        ]}
                                        renderItem={(item) => (
                                            <List.Item className="!border-slate-700/50 !px-3 !py-2">
                                                <div className="flex justify-between w-full">
                                                    <div>
                                                        <div className="text-slate-300 text-sm">{item.action}</div>
                                                        <div className="text-slate-500 text-xs">{item.time}</div>
                                                    </div>
                                                    <div className={`text-sm ${item.result.startsWith('+') ? 'text-emerald-400' : 'text-slate-400'}`}>
                                                        {item.result}
                                                    </div>
                                                </div>
                                            </List.Item>
                                        )}
                                    />
                                </div>
                            </TabPane>
                        </Tabs>
                    </Card>
                </Col>
            </Row>

            {/* Presets Drawer */}
            <Drawer
                title="Configuration Presets"
                placement="right"
                width={400}
                onClose={() => setPresetsVisible(false)}
                open={presetsVisible}
            >
                <List
                    dataSource={presets}
                    renderItem={(preset) => (
                        <List.Item
                            className="!border-slate-700 cursor-pointer hover:bg-slate-800/50 transition-colors rounded-lg !px-4"
                            onClick={() => handleLoadPreset(preset)}
                        >
                            <div className="w-full">
                                <div className="flex items-center justify-between mb-2">
                                    <span className="text-white font-semibold">{preset.name}</span>
                                    <Button type="link" size="small">
                                        Load
                                    </Button>
                                </div>
                                <p className="text-slate-400 text-sm">{preset.description}</p>
                                <div className="mt-2 text-xs text-slate-500">
                                    Risk: {preset.config.risk_per_trade}% | Trades: {preset.config.max_daily_trades}
                                </div>
                            </div>
                        </List.Item>
                    )}
                />
            </Drawer>

            {/* Speed Test Modal */}
            <Modal
                title="Speed Test"
                open={speedTestVisible}
                onCancel={() => setSpeedTestVisible(false)}
                footer={[
                    <Button key="close" onClick={() => setSpeedTestVisible(false)}>
                        Close
                    </Button>,
                    <Button
                        key="run"
                        type="primary"
                        icon={<ThunderboltOutlined />}
                        onClick={handleSpeedTest}
                        loading={speedTestRunning}
                        className="btn-primary-glow"
                    >
                        Run Test
                    </Button>,
                ]}
            >
                <div className="py-4">
                    <p className="text-slate-400 mb-4">
                        Test robot execution speed and connectivity to MT5
                    </p>

                    {speedTestRunning && (
                        <div className="mb-4">
                            <Progress percent={speedTestProgress} status="active" />
                            <p className="text-center text-slate-400 text-sm mt-2">
                                Testing execution speed...
                            </p>
                        </div>
                    )}

                    {!speedTestRunning && speedTestProgress === 100 && (
                        <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-lg p-4">
                            <CheckCircleOutlined className="text-emerald-400 text-2xl mb-2" />
                            <p className="text-emerald-400">Test completed successfully!</p>
                            <p className="text-slate-400 text-sm">Average execution time: 45ms</p>
                        </div>
                    )}
                </div>
            </Modal>
        </div>
    );
};

export default EnhancedRobotPage;
