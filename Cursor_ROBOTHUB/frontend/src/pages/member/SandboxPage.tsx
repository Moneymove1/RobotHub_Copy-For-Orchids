/**
 * Member Sandbox Page - Robot Testing Environment
 * Allows users to test robot configurations before going live
 * Includes backtesting, demo trading, and performance analysis
 */
import React, { useState, useEffect } from 'react';
import {
    Card,
    Button,
    Select,
    DatePicker,
    Slider,
    Form,
    Tabs,
    Table,
    Tag,
    Progress,
    Statistic,
    Row,
    Col,
    Typography,
    Space,
    Spin,
    Alert,
    Tooltip,
    Switch,
    Divider,
    Modal,
    message
} from 'antd';
import {
    ExperimentOutlined,
    PlayCircleOutlined,
    PauseCircleOutlined,
    LineChartOutlined,
    HistoryOutlined,
    SettingOutlined,
    ThunderboltOutlined,
    SafetyOutlined,
    DollarOutlined,
    TrophyOutlined,
    WarningOutlined,
    CheckCircleOutlined,
    ReloadOutlined,
    DownloadOutlined,
    RocketOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';
import { apiService } from '../../services/api';
import ConfigButtons, { RobotConfig, DEFAULT_CONFIG } from '../../components/robot/ConfigButtons';

const { Title, Text, Paragraph } = Typography;
const { TabPane } = Tabs;
const { Option } = Select;
const { RangePicker } = DatePicker;

// Backtest result interface
interface BacktestResult {
    id: string;
    symbol: string;
    timeframe: string;
    startDate: string;
    endDate: string;
    initialBalance: number;
    finalBalance: number;
    profit: number;
    profitPercent: number;
    totalTrades: number;
    winningTrades: number;
    losingTrades: number;
    winRate: number;
    maxDrawdown: number;
    maxDrawdownPercent: number;
    sharpeRatio: number;
    profitFactor: number;
    avgWin: number;
    avgLoss: number;
    avgTradeDuration: string;
    status: 'pending' | 'running' | 'completed' | 'failed';
    createdAt: string;
    completedAt?: string;
    config: RobotConfig;
    trades: BacktestTrade[];
}

interface BacktestTrade {
    id: string;
    openTime: string;
    closeTime: string;
    symbol: string;
    type: 'BUY' | 'SELL';
    volume: number;
    openPrice: number;
    closePrice: number;
    profit: number;
    pips: number;
}

// Mock backtest results for demo
const MOCK_RESULTS: BacktestResult[] = [
    {
        id: '1',
        symbol: 'XAUUSD',
        timeframe: 'M15',
        startDate: '2024-01-01',
        endDate: '2024-06-30',
        initialBalance: 10000,
        finalBalance: 13245,
        profit: 3245,
        profitPercent: 32.45,
        totalTrades: 156,
        winningTrades: 105,
        losingTrades: 51,
        winRate: 67.3,
        maxDrawdown: 850,
        maxDrawdownPercent: 8.5,
        sharpeRatio: 1.85,
        profitFactor: 2.1,
        avgWin: 45.5,
        avgLoss: 28.3,
        avgTradeDuration: '2h 45m',
        status: 'completed',
        createdAt: '2024-06-30T10:00:00Z',
        completedAt: '2024-06-30T10:05:00Z',
        config: DEFAULT_CONFIG,
        trades: []
    }
];

const SandboxPage: React.FC = () => {
    const [form] = Form.useForm();
    const [loading, setLoading] = useState(false);
    const [running, setRunning] = useState(false);
    const [progress, setProgress] = useState(0);
    const [results, setResults] = useState<BacktestResult[]>(MOCK_RESULTS);
    const [selectedResult, setSelectedResult] = useState<BacktestResult | null>(null);
    const [config, setConfig] = useState<RobotConfig>(DEFAULT_CONFIG);
    const [activeTab, setActiveTab] = useState('backtest');
    const [demoMode, setDemoMode] = useState(false);
    const [detailModalOpen, setDetailModalOpen] = useState(false);

    // Simulate backtest progress
    useEffect(() => {
        let interval: NodeJS.Timeout;
        if (running && progress < 100) {
            interval = setInterval(() => {
                setProgress(prev => {
                    const next = prev + Math.random() * 15;
                    if (next >= 100) {
                        setRunning(false);
                        message.success('Backtest completed!');
                        return 100;
                    }
                    return next;
                });
            }, 500);
        }
        return () => clearInterval(interval);
    }, [running, progress]);

    // Start backtest
    const handleStartBacktest = async (values: any) => {
        try {
            setLoading(true);
            setProgress(0);
            setRunning(true);

            // In production, this would call the API
            // await apiService.post('/sandbox/backtest', { config, ...values });

            // Simulate API call
            await new Promise(resolve => setTimeout(resolve, 1000));

            message.info('Backtest started...');
        } catch (error) {
            message.error('Failed to start backtest');
            setRunning(false);
        } finally {
            setLoading(false);
        }
    };

    // View result details
    const viewResultDetails = (result: BacktestResult) => {
        setSelectedResult(result);
        setDetailModalOpen(true);
    };

    // Export results
    const handleExport = (result: BacktestResult) => {
        const data = JSON.stringify(result, null, 2);
        const blob = new Blob([data], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `backtest_${result.id}_${dayjs().format('YYYYMMDD')}.json`;
        a.click();
        URL.revokeObjectURL(url);
    };

    // Deploy to live
    const handleDeployToLive = (result: BacktestResult) => {
        Modal.confirm({
            title: 'Deploy Configuration to Live Trading?',
            content: (
                <div>
                    <Paragraph>
                        This will apply the backtest configuration to your live robot.
                    </Paragraph>
                    <Alert
                        message="Warning"
                        description="Make sure you understand the risks. Past performance does not guarantee future results."
                        type="warning"
                        showIcon
                    />
                </div>
            ),
            okText: 'Deploy to Live',
            okType: 'primary',
            onOk: () => {
                message.success('Configuration deployed to live trading!');
            }
        });
    };

    // Results table columns
    const resultsColumns = [
        {
            title: 'Date',
            dataIndex: 'createdAt',
            key: 'date',
            render: (date: string) => dayjs(date).format('MMM D, YYYY'),
        },
        {
            title: 'Symbol',
            dataIndex: 'symbol',
            key: 'symbol',
            render: (symbol: string) => <Tag color="gold">{symbol}</Tag>,
        },
        {
            title: 'Period',
            key: 'period',
            render: (record: BacktestResult) => (
                <Text className="text-slate-400 text-xs">
                    {dayjs(record.startDate).format('MMM D')} - {dayjs(record.endDate).format('MMM D, YYYY')}
                </Text>
            ),
        },
        {
            title: 'Profit',
            key: 'profit',
            render: (record: BacktestResult) => (
                <div>
                    <Text className={`font-mono font-semibold ${record.profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        {record.profit >= 0 ? '+' : ''}{record.profit.toFixed(2)} USD
                    </Text>
                    <Text className={`block text-xs ${record.profitPercent >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        ({record.profitPercent >= 0 ? '+' : ''}{record.profitPercent.toFixed(2)}%)
                    </Text>
                </div>
            ),
            sorter: (a: BacktestResult, b: BacktestResult) => a.profit - b.profit,
        },
        {
            title: 'Win Rate',
            dataIndex: 'winRate',
            key: 'winRate',
            render: (rate: number) => (
                <Progress 
                    percent={rate} 
                    size="small" 
                    strokeColor={rate >= 60 ? '#10b981' : rate >= 50 ? '#f59e0b' : '#ef4444'}
                    format={(pct) => `${pct?.toFixed(1)}%`}
                    style={{ width: 80 }}
                />
            ),
        },
        {
            title: 'Drawdown',
            key: 'drawdown',
            render: (record: BacktestResult) => (
                <Text className="text-red-400">
                    {record.maxDrawdownPercent.toFixed(1)}%
                </Text>
            ),
        },
        {
            title: 'Status',
            dataIndex: 'status',
            key: 'status',
            render: (status: string) => {
                const colors: Record<string, string> = {
                    completed: 'success',
                    running: 'processing',
                    pending: 'default',
                    failed: 'error'
                };
                return <Tag color={colors[status]}>{status.toUpperCase()}</Tag>;
            },
        },
        {
            title: 'Actions',
            key: 'actions',
            render: (record: BacktestResult) => (
                <Space size="small">
                    <Tooltip title="View Details">
                        <Button 
                            type="text" 
                            icon={<LineChartOutlined />} 
                            onClick={() => viewResultDetails(record)}
                            className="text-blue-400"
                        />
                    </Tooltip>
                    <Tooltip title="Export">
                        <Button 
                            type="text" 
                            icon={<DownloadOutlined />} 
                            onClick={() => handleExport(record)}
                            className="text-slate-400"
                        />
                    </Tooltip>
                    {record.status === 'completed' && record.profit > 0 && (
                        <Tooltip title="Deploy to Live">
                            <Button 
                                type="text" 
                                icon={<RocketOutlined />} 
                                onClick={() => handleDeployToLive(record)}
                                className="text-emerald-400"
                            />
                        </Tooltip>
                    )}
                </Space>
            ),
        },
    ];

    return (
        <div className="sandbox-page max-w-7xl mx-auto px-4 py-8">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-3">
                    <div className="h-12 w-12 bg-purple-500/10 rounded-xl flex items-center justify-center border border-purple-500/20">
                        <ExperimentOutlined className="text-2xl text-purple-500" />
                    </div>
                    <div>
                        <Title level={2} className="!text-white !mb-0">
                            Trading Sandbox
                        </Title>
                        <Text className="text-slate-400">
                            Test and optimize your robot before going live
                        </Text>
                    </div>
                </div>

                {/* Demo Mode Toggle */}
                <div className="flex items-center gap-3">
                    <Text className="text-slate-400">Demo Trading</Text>
                    <Switch
                        checked={demoMode}
                        onChange={setDemoMode}
                        checkedChildren="ON"
                        unCheckedChildren="OFF"
                    />
                </div>
            </div>

            {/* Alert for Demo Mode */}
            {demoMode && (
                <Alert
                    message="Demo Trading Mode Active"
                    description="Robot is running on a virtual demo account. No real money is at risk."
                    type="info"
                    showIcon
                    className="mb-6 !bg-blue-500/10 !border-blue-500/20"
                />
            )}

            <Tabs activeKey={activeTab} onChange={setActiveTab}>
                {/* Backtest Tab */}
                <TabPane
                    tab={<span><HistoryOutlined /> Backtesting</span>}
                    key="backtest"
                >
                    <Row gutter={[24, 24]}>
                        {/* Configuration Panel */}
                        <Col xs={24} lg={10}>
                            <Card 
                                title={
                                    <div className="flex items-center gap-2">
                                        <SettingOutlined />
                                        <span>Backtest Configuration</span>
                                    </div>
                                }
                                className="bg-slate-800/40 border-slate-700/50"
                            >
                                <Form
                                    form={form}
                                    layout="vertical"
                                    onFinish={handleStartBacktest}
                                    initialValues={{
                                        symbol: 'XAUUSD',
                                        timeframe: 'M15',
                                        dateRange: [dayjs().subtract(6, 'month'), dayjs()],
                                        initialBalance: 10000
                                    }}
                                >
                                    <Form.Item
                                        name="symbol"
                                        label={<span className="text-slate-300">Trading Symbol</span>}
                                    >
                                        <Select size="large">
                                            <Option value="XAUUSD">XAUUSD (Gold)</Option>
                                            <Option value="XAGUSD">XAGUSD (Silver)</Option>
                                            <Option value="EURUSD">EUR/USD</Option>
                                            <Option value="GBPUSD">GBP/USD</Option>
                                        </Select>
                                    </Form.Item>

                                    <Form.Item
                                        name="dateRange"
                                        label={<span className="text-slate-300">Testing Period</span>}
                                    >
                                        <RangePicker 
                                            size="large" 
                                            className="w-full"
                                            format="YYYY-MM-DD"
                                        />
                                    </Form.Item>

                                    <Form.Item
                                        name="initialBalance"
                                        label={<span className="text-slate-300">Initial Balance ($)</span>}
                                    >
                                        <Slider
                                            min={1000}
                                            max={100000}
                                            step={1000}
                                            marks={{
                                                1000: '$1K',
                                                10000: '$10K',
                                                50000: '$50K',
                                                100000: '$100K'
                                            }}
                                        />
                                    </Form.Item>

                                    <Divider className="!border-slate-700" />

                                    <Title level={5} className="!text-white !mb-4">
                                        Robot Parameters
                                    </Title>
                                    
                                    <ConfigButtons
                                        initialConfig={config}
                                        onConfigChange={setConfig}
                                        disabled={running}
                                        compact
                                    />

                                    <Divider className="!border-slate-700" />

                                    {running ? (
                                        <div className="text-center py-4">
                                            <Spin size="large" />
                                            <Progress 
                                                percent={Math.round(progress)} 
                                                status="active"
                                                className="mt-4"
                                            />
                                            <Text className="text-slate-400 block mt-2">
                                                Processing historical data...
                                            </Text>
                                            <Button
                                                danger
                                                onClick={() => setRunning(false)}
                                                className="mt-4"
                                            >
                                                <PauseCircleOutlined /> Cancel
                                            </Button>
                                        </div>
                                    ) : (
                                        <Button
                                            type="primary"
                                            htmlType="submit"
                                            size="large"
                                            block
                                            loading={loading}
                                            className="bg-purple-500 hover:bg-purple-600 border-0 h-12"
                                        >
                                            <PlayCircleOutlined /> Start Backtest
                                        </Button>
                                    )}
                                </Form>
                            </Card>
                        </Col>

                        {/* Results Panel */}
                        <Col xs={24} lg={14}>
                            <Card 
                                title={
                                    <div className="flex items-center justify-between w-full">
                                        <div className="flex items-center gap-2">
                                            <LineChartOutlined />
                                            <span>Backtest Results</span>
                                        </div>
                                        <Button 
                                            icon={<ReloadOutlined />} 
                                            size="small"
                                            className="border-slate-600"
                                        >
                                            Refresh
                                        </Button>
                                    </div>
                                }
                                className="bg-slate-800/40 border-slate-700/50"
                                bodyStyle={{ padding: 0 }}
                            >
                                <Table
                                    columns={resultsColumns}
                                    dataSource={results}
                                    rowKey="id"
                                    pagination={{ pageSize: 5 }}
                                    size="small"
                                />
                            </Card>
                        </Col>
                    </Row>
                </TabPane>

                {/* Demo Trading Tab */}
                <TabPane
                    tab={<span><ThunderboltOutlined /> Demo Trading</span>}
                    key="demo"
                >
                    <Row gutter={[24, 24]}>
                        {/* Stats Cards */}
                        <Col xs={12} sm={6}>
                            <Card className="bg-slate-800/40 border-slate-700/50">
                                <Statistic
                                    title={<span className="text-slate-400">Demo Balance</span>}
                                    value={10000}
                                    prefix="$"
                                    valueStyle={{ color: '#fff' }}
                                />
                            </Card>
                        </Col>
                        <Col xs={12} sm={6}>
                            <Card className="bg-slate-800/40 border-slate-700/50">
                                <Statistic
                                    title={<span className="text-slate-400">Today's P/L</span>}
                                    value={125.50}
                                    prefix="+"
                                    suffix="USD"
                                    valueStyle={{ color: '#10b981' }}
                                />
                            </Card>
                        </Col>
                        <Col xs={12} sm={6}>
                            <Card className="bg-slate-800/40 border-slate-700/50">
                                <Statistic
                                    title={<span className="text-slate-400">Open Trades</span>}
                                    value={2}
                                    valueStyle={{ color: '#3b82f6' }}
                                />
                            </Card>
                        </Col>
                        <Col xs={12} sm={6}>
                            <Card className="bg-slate-800/40 border-slate-700/50">
                                <Statistic
                                    title={<span className="text-slate-400">Win Rate</span>}
                                    value={68.5}
                                    suffix="%"
                                    valueStyle={{ color: '#f59e0b' }}
                                />
                            </Card>
                        </Col>
                    </Row>

                    <Card 
                        className="bg-slate-800/40 border-slate-700/50 mt-6"
                    >
                        <div className="text-center py-12">
                            {demoMode ? (
                                <>
                                    <div className="w-20 h-20 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-emerald-500/20">
                                        <CheckCircleOutlined className="text-4xl text-emerald-500" />
                                    </div>
                                    <Title level={3} className="!text-white">
                                        Demo Trading Active
                                    </Title>
                                    <Paragraph className="text-slate-400 max-w-lg mx-auto">
                                        Your robot is running on a demo account. 
                                        Monitor its performance in real market conditions without risking real money.
                                    </Paragraph>
                                    <Button
                                        danger
                                        size="large"
                                        onClick={() => setDemoMode(false)}
                                        className="mt-4"
                                    >
                                        <PauseCircleOutlined /> Stop Demo Trading
                                    </Button>
                                </>
                            ) : (
                                <>
                                    <div className="w-20 h-20 bg-slate-700/50 rounded-full flex items-center justify-center mx-auto mb-4">
                                        <ThunderboltOutlined className="text-4xl text-slate-500" />
                                    </div>
                                    <Title level={3} className="!text-white">
                                        Start Demo Trading
                                    </Title>
                                    <Paragraph className="text-slate-400 max-w-lg mx-auto">
                                        Test your robot configuration with real market data 
                                        using a virtual $10,000 demo account.
                                    </Paragraph>
                                    <Button
                                        type="primary"
                                        size="large"
                                        onClick={() => setDemoMode(true)}
                                        className="mt-4 bg-emerald-500 hover:bg-emerald-600 border-0"
                                    >
                                        <PlayCircleOutlined /> Start Demo Trading
                                    </Button>
                                </>
                            )}
                        </div>
                    </Card>
                </TabPane>

                {/* Optimization Tab */}
                <TabPane
                    tab={<span><TrophyOutlined /> Optimization</span>}
                    key="optimize"
                >
                    <Alert
                        message="AI-Powered Optimization"
                        description="Our AI will analyze your backtest results and suggest optimal parameter combinations for your trading style."
                        type="info"
                        showIcon
                        className="mb-6 !bg-purple-500/10 !border-purple-500/20"
                    />

                    <Card className="bg-slate-800/40 border-slate-700/50">
                        <div className="text-center py-12">
                            <div className="w-20 h-20 bg-purple-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-purple-500/20">
                                <TrophyOutlined className="text-4xl text-purple-500" />
                            </div>
                            <Title level={3} className="!text-white">
                                Optimize Your Strategy
                            </Title>
                            <Paragraph className="text-slate-400 max-w-lg mx-auto">
                                Run multiple backtests with varying parameters to find the optimal configuration.
                                Our AI will analyze the results and recommend the best settings.
                            </Paragraph>
                            <Button
                                type="primary"
                                size="large"
                                className="mt-4 bg-purple-500 hover:bg-purple-600 border-0"
                            >
                                <ThunderboltOutlined /> Start Optimization
                            </Button>
                        </div>
                    </Card>
                </TabPane>
            </Tabs>

            {/* Result Detail Modal */}
            <Modal
                title="Backtest Results"
                open={detailModalOpen}
                onCancel={() => setDetailModalOpen(false)}
                footer={[
                    <Button key="export" icon={<DownloadOutlined />} onClick={() => selectedResult && handleExport(selectedResult)}>
                        Export
                    </Button>,
                    <Button 
                        key="deploy" 
                        type="primary" 
                        icon={<RocketOutlined />}
                        onClick={() => selectedResult && handleDeployToLive(selectedResult)}
                        disabled={!selectedResult || selectedResult.profit <= 0}
                        className="bg-emerald-500 border-0"
                    >
                        Deploy to Live
                    </Button>
                ]}
                width={800}
            >
                {selectedResult && (
                    <div>
                        {/* Summary Stats */}
                        <Row gutter={[16, 16]} className="mb-6">
                            <Col span={6}>
                                <Statistic
                                    title="Total Profit"
                                    value={selectedResult.profit}
                                    prefix="$"
                                    valueStyle={{ color: selectedResult.profit >= 0 ? '#10b981' : '#ef4444' }}
                                />
                            </Col>
                            <Col span={6}>
                                <Statistic
                                    title="Return"
                                    value={selectedResult.profitPercent}
                                    suffix="%"
                                    valueStyle={{ color: selectedResult.profitPercent >= 0 ? '#10b981' : '#ef4444' }}
                                />
                            </Col>
                            <Col span={6}>
                                <Statistic
                                    title="Win Rate"
                                    value={selectedResult.winRate}
                                    suffix="%"
                                />
                            </Col>
                            <Col span={6}>
                                <Statistic
                                    title="Total Trades"
                                    value={selectedResult.totalTrades}
                                />
                            </Col>
                        </Row>

                        <Divider />

                        {/* Detailed Stats */}
                        <Row gutter={[16, 16]}>
                            <Col span={12}>
                                <div className="bg-slate-100 dark:bg-slate-800 rounded-lg p-4">
                                    <Title level={5}>Performance Metrics</Title>
                                    <div className="space-y-2">
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Profit Factor:</Text>
                                            <Text strong>{selectedResult.profitFactor.toFixed(2)}</Text>
                                        </div>
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Sharpe Ratio:</Text>
                                            <Text strong>{selectedResult.sharpeRatio.toFixed(2)}</Text>
                                        </div>
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Avg Win:</Text>
                                            <Text strong className="text-emerald-500">${selectedResult.avgWin.toFixed(2)}</Text>
                                        </div>
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Avg Loss:</Text>
                                            <Text strong className="text-red-500">-${selectedResult.avgLoss.toFixed(2)}</Text>
                                        </div>
                                    </div>
                                </div>
                            </Col>
                            <Col span={12}>
                                <div className="bg-slate-100 dark:bg-slate-800 rounded-lg p-4">
                                    <Title level={5}>Risk Metrics</Title>
                                    <div className="space-y-2">
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Max Drawdown:</Text>
                                            <Text strong className="text-red-500">${selectedResult.maxDrawdown.toFixed(2)}</Text>
                                        </div>
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Max DD %:</Text>
                                            <Text strong className="text-red-500">{selectedResult.maxDrawdownPercent.toFixed(2)}%</Text>
                                        </div>
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Winning Trades:</Text>
                                            <Text strong>{selectedResult.winningTrades}</Text>
                                        </div>
                                        <div className="flex justify-between">
                                            <Text className="text-slate-500">Losing Trades:</Text>
                                            <Text strong>{selectedResult.losingTrades}</Text>
                                        </div>
                                    </div>
                                </div>
                            </Col>
                        </Row>

                        <Divider />

                        {/* Configuration Used */}
                        <div className="bg-slate-100 dark:bg-slate-800 rounded-lg p-4">
                            <Title level={5}>Configuration Used</Title>
                            <Row gutter={16}>
                                <Col span={6}>
                                    <Text className="text-slate-500 block">Risk:</Text>
                                    <Text strong>{selectedResult.config.riskPercent}%</Text>
                                </Col>
                                <Col span={6}>
                                    <Text className="text-slate-500 block">Timeframe:</Text>
                                    <Text strong>{selectedResult.config.timeframe}</Text>
                                </Col>
                                <Col span={6}>
                                    <Text className="text-slate-500 block">Max Trades:</Text>
                                    <Text strong>{selectedResult.config.maxTrades}</Text>
                                </Col>
                                <Col span={6}>
                                    <Text className="text-slate-500 block">Symbol:</Text>
                                    <Text strong>{selectedResult.config.symbol}</Text>
                                </Col>
                            </Row>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    );
};

export default SandboxPage;
