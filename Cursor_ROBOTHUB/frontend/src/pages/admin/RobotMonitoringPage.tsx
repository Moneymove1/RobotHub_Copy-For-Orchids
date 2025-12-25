/**
 * Admin Robot Monitoring Dashboard
 * Real-time monitoring of all active client robots
 * Lists all running robot instances with status, balance, PNL
 */
import React, { useState, useEffect } from 'react';
import {
    Card,
    Table,
    Tag,
    Button,
    Input,
    Select,
    Space,
    Modal,
    Statistic,
    Row,
    Col,
    Typography,
    Badge,
    Avatar,
    Tooltip,
    message,
    Tabs,
    Progress,
    Alert
} from 'antd';
import {
    RobotOutlined,
    SearchOutlined,
    ReloadOutlined,
    EyeOutlined,
    MessageOutlined,
    PauseCircleOutlined,
    PlayCircleOutlined,
    WarningOutlined,
    SyncOutlined,
    DollarOutlined,
    UserOutlined,
    DesktopOutlined,
    ThunderboltOutlined,
    LineChartOutlined
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;
const { TabPane } = Tabs;

// Types
// Types
interface RobotInstance {
    id: string;
    userId: string;
    userName: string;
    userEmail: string;
    robotName: string;
    robotVersion: string;
    accountLogin: string;
    broker: string;
    platform: 'mt4' | 'mt5';
    status: 'running' | 'stopped' | 'error' | 'paused';
    balance: number;
    equity: number;
    profit: number;
    profitPercent: number;
    openTrades: number;
    totalTrades: number;
    winRate: number;
    lastSync: string;
    createdAt: string;
    config: {
        riskPerTrade: number;
        pairs: string[];
        maxDailyTrades: number;
        tradingHours: any;
    };
}

// Demo data
const MOCK_ROBOTS: RobotInstance[] = [
    {
        id: '1',
        userId: 'u1',
        userName: 'John Smith',
        userEmail: 'john@example.com',
        robotName: 'Gold Scalper Pro',
        robotVersion: '2.1.0',
        accountLogin: '1541490',
        broker: 'PuPrime',
        platform: 'mt4',
        status: 'running',
        balance: 10000,
        equity: 10245,
        profit: 245,
        profitPercent: 2.45,
        openTrades: 2,
        totalTrades: 156,
        winRate: 68.5,
        lastSync: new Date().toISOString(),
        createdAt: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString(),
        config: { riskPerTrade: 1, pairs: ['XAUUSD'], maxDailyTrades: 5, tradingHours: {} }
    },
    {
        id: '2',
        userId: 'u2',
        userName: 'Sarah Johnson',
        userEmail: 'sarah@example.com',
        robotName: 'Gold Scalper Pro',
        robotVersion: '2.1.0',
        accountLogin: '789456',
        broker: 'IC Markets',
        platform: 'mt5',
        status: 'running',
        balance: 25000,
        equity: 26150,
        profit: 1150,
        profitPercent: 4.6,
        openTrades: 1,
        totalTrades: 89,
        winRate: 72.3,
        lastSync: new Date().toISOString(),
        createdAt: new Date(Date.now() - 15 * 24 * 60 * 60 * 1000).toISOString(),
        config: { riskPerTrade: 0.5, pairs: ['XAUUSD'], maxDailyTrades: 3, tradingHours: {} }
    },
];

const RobotMonitoringPage: React.FC = () => {
    const [robots, setRobots] = useState<RobotInstance[]>(MOCK_ROBOTS);
    const [loading, setLoading] = useState(false);
    const [searchTerm, setSearchTerm] = useState('');
    const [statusFilter, setStatusFilter] = useState<string>('all');
    const [selectedRobot, setSelectedRobot] = useState<RobotInstance | null>(null);
    const [detailModalOpen, setDetailModalOpen] = useState(false);
    const [refreshing, setRefreshing] = useState(false);

    // Stats
    const stats = {
        total: robots.length,
        running: robots.filter(r => r.status === 'running').length,
        stopped: robots.filter(r => r.status === 'stopped').length,
        error: robots.filter(r => r.status === 'error').length,
        paused: robots.filter(r => r.status === 'paused').length,
        totalBalance: robots.reduce((sum, r) => sum + r.balance, 0),
        totalProfit: robots.reduce((sum, r) => sum + r.profit, 0),
        avgWinRate: robots.reduce((sum, r) => sum + r.winRate, 0) / robots.length,
    };

    // Load robots
    const loadRobots = async () => {
        try {
            setLoading(true);
            const response = await apiService.get('/admin/robot-instances');
            // Ensure response data conforms to expected structure if needed
            setRobots(response.data || MOCK_ROBOTS);
        } catch (error) {
            console.error('Failed to load robots:', error);
            // setRobots(MOCK_ROBOTS); // Fallback to mock data for demo
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadRobots();
    }, []);

    // Refresh all
    const handleRefresh = async () => {
        setRefreshing(true);
        await loadRobots();
        message.success('Robot data refreshed');
        setRefreshing(false);
    };

    // Filter robots
    const filteredRobots = robots.filter(robot => {
        const matchesSearch =
            robot.userName.toLowerCase().includes(searchTerm.toLowerCase()) ||
            robot.userEmail.toLowerCase().includes(searchTerm.toLowerCase()) ||
            robot.accountLogin.includes(searchTerm);
        const matchesStatus = statusFilter === 'all' || robot.status === statusFilter;
        return matchesSearch && matchesStatus;
    });

    // Status tag color
    const getStatusColor = (status: string) => {
        switch (status) {
            case 'running': return 'success';
            case 'stopped': return 'default';
            case 'error': return 'error';
            case 'paused': return 'warning';
            default: return 'default';
        }
    };

    // Status icon
    const getStatusIcon = (status: string) => {
        switch (status) {
            case 'running': return <SyncOutlined spin />;
            case 'stopped': return <PauseCircleOutlined />;
            case 'error': return <WarningOutlined />;
            case 'paused': return <PauseCircleOutlined />;
            default: return null;
        }
    };

    // View robot details
    const viewRobotDetails = (robot: RobotInstance) => {
        setSelectedRobot(robot);
        setDetailModalOpen(true);
    };

    // Table columns
    const columns = [
        {
            title: 'Client',
            key: 'client',
            render: (robot: RobotInstance) => (
                <div className="flex items-center gap-3">
                    <Avatar icon={<UserOutlined />} className="bg-slate-600" />
                    <div>
                        <Text strong className="text-white block">{robot.userName}</Text>
                        <Text className="text-slate-400 text-xs">{robot.userEmail}</Text>
                    </div>
                </div>
            ),
        },
        {
            title: 'Account',
            key: 'account',
            render: (robot: RobotInstance) => (
                <div>
                    <Text className="text-white font-mono">{robot.accountLogin}</Text>
                    <div className="flex items-center gap-2 mt-1">
                        <Tag className="m-0 text-xs">{robot.broker}</Tag>
                        <Tag className="m-0 text-xs" color={robot.platform === 'mt5' ? 'green' : 'blue'}>
                            {robot.platform.toUpperCase()}
                        </Tag>
                    </div>
                </div>
            ),
        },
        {
            title: 'Status',
            key: 'status',
            render: (robot: RobotInstance) => (
                <Tag color={getStatusColor(robot.status)} icon={getStatusIcon(robot.status)}>
                    {robot.status.toUpperCase()}
                </Tag>
            ),
            filters: [
                { text: 'Running', value: 'running' },
                { text: 'Stopped', value: 'stopped' },
                { text: 'Error', value: 'error' },
                { text: 'Paused', value: 'paused' },
            ],
            onFilter: (value: any, record: RobotInstance) => record.status === value,
        },
        {
            title: 'Balance',
            key: 'balance',
            render: (robot: RobotInstance) => (
                <Text className="text-white font-mono">
                    ${robot.balance.toLocaleString()}
                </Text>
            ),
            sorter: (a: RobotInstance, b: RobotInstance) => a.balance - b.balance,
        },
        {
            title: 'P/L',
            key: 'profit',
            render: (robot: RobotInstance) => (
                <div>
                    <Text className={`font-mono font-semibold ${robot.profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        {robot.profit >= 0 ? '+' : ''}{robot.profit.toLocaleString()} USD
                    </Text>
                    <Text className={`block text-xs ${robot.profitPercent >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                        ({robot.profitPercent >= 0 ? '+' : ''}{robot.profitPercent.toFixed(2)}%)
                    </Text>
                </div>
            ),
            sorter: (a: RobotInstance, b: RobotInstance) => a.profit - b.profit,
        },
        {
            title: 'Open Trades',
            key: 'openTrades',
            dataIndex: 'openTrades',
            render: (trades: number) => (
                <Badge count={trades} showZero color={trades > 0 ? '#10b981' : '#64748b'} />
            ),
        },
        {
            title: 'Win Rate',
            key: 'winRate',
            render: (robot: RobotInstance) => (
                <Progress
                    percent={robot.winRate}
                    size="small"
                    strokeColor={robot.winRate >= 60 ? '#10b981' : robot.winRate >= 50 ? '#f59e0b' : '#ef4444'}
                    format={(percent) => `${percent?.toFixed(1)}%`}
                    style={{ width: 100 }}
                />
            ),
        },
        {
            title: 'Config',
            key: 'config',
            render: (robot: RobotInstance) => (
                <Space size={4} wrap>
                    <Tooltip title="Risk">
                        <Tag className="m-0 text-xs">{robot.config.riskPerTrade}%</Tag>
                    </Tooltip>
                    <Tooltip title="Pairs">
                        <Tag className="m-0 text-xs">{(robot.config.pairs || []).map(p => p).join(',')}</Tag>
                    </Tooltip>
                </Space>
            ),
        },
        {
            title: 'Actions',
            key: 'actions',
            render: (robot: RobotInstance) => (
                <Space>
                    <Tooltip title="View Details">
                        <Button
                            type="text"
                            icon={<EyeOutlined />}
                            onClick={() => viewRobotDetails(robot)}
                            className="text-slate-400 hover:text-white"
                        />
                    </Tooltip>
                    <Tooltip title="Message Client">
                        <Button
                            type="text"
                            icon={<MessageOutlined />}
                            className="text-blue-400 hover:text-blue-300"
                        />
                    </Tooltip>
                    <Tooltip title={robot.status === 'running' ? 'Pause Robot' : 'Start Robot'}>
                        <Button
                            type="text"
                            icon={robot.status === 'running' ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
                            className={robot.status === 'running' ? 'text-amber-400' : 'text-emerald-400'}
                        />
                    </Tooltip>
                </Space>
            ),
        },
    ];

    return (
        <div className="robot-monitoring-page">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div>
                    <Title level={2} className="!text-white !mb-1">
                        <RobotOutlined className="mr-3" />
                        Robot Monitoring
                    </Title>
                    <Text className="text-slate-400">
                        Real-time monitoring of all active trading robots
                    </Text>
                </div>
                <Button
                    icon={<ReloadOutlined spin={refreshing} />}
                    onClick={handleRefresh}
                    className="bg-slate-700 border-slate-600 text-white hover:bg-slate-600"
                >
                    Refresh All
                </Button>
            </div>

            {/* Stats Cards */}
            <Row gutter={[16, 16]} className="mb-6">
                <Col xs={12} sm={6} lg={3}>
                    <Card className="bg-slate-800/50 border-slate-700 text-center">
                        <Statistic
                            title={<span className="text-slate-400">Total Robots</span>}
                            value={stats.total}
                            valueStyle={{ color: '#fff' }}
                            prefix={<RobotOutlined />}
                        />
                    </Card>
                </Col>
                <Col xs={12} sm={6} lg={3}>
                    <Card className="bg-slate-800/50 border-slate-700 text-center">
                        <Statistic
                            title={<span className="text-slate-400">Running</span>}
                            value={stats.running}
                            valueStyle={{ color: '#10b981' }}
                            prefix={<ThunderboltOutlined />}
                        />
                    </Card>
                </Col>
                <Col xs={12} sm={6} lg={3}>
                    <Card className="bg-slate-800/50 border-slate-700 text-center">
                        <Statistic
                            title={<span className="text-slate-400">Errors</span>}
                            value={stats.error}
                            valueStyle={{ color: stats.error > 0 ? '#ef4444' : '#64748b' }}
                            prefix={<WarningOutlined />}
                        />
                    </Card>
                </Col>
                <Col xs={12} sm={6} lg={3}>
                    <Card className="bg-slate-800/50 border-slate-700 text-center">
                        <Statistic
                            title={<span className="text-slate-400">Total Balance</span>}
                            value={stats.totalBalance}
                            valueStyle={{ color: '#fff' }}
                            prefix={<DollarOutlined />}
                            precision={0}
                        />
                    </Card>
                </Col>
                <Col xs={12} sm={6} lg={3}>
                    <Card className="bg-slate-800/50 border-slate-700 text-center">
                        <Statistic
                            title={<span className="text-slate-400">Total P/L</span>}
                            value={stats.totalProfit}
                            valueStyle={{ color: stats.totalProfit >= 0 ? '#10b981' : '#ef4444' }}
                            prefix={stats.totalProfit >= 0 ? '+' : ''}
                            suffix="USD"
                            precision={0}
                        />
                    </Card>
                </Col>
                <Col xs={12} sm={6} lg={3}>
                    <Card className="bg-slate-800/50 border-slate-700 text-center">
                        <Statistic
                            title={<span className="text-slate-400">Avg Win Rate</span>}
                            value={stats.avgWinRate}
                            valueStyle={{ color: stats.avgWinRate >= 60 ? '#10b981' : '#f59e0b' }}
                            suffix="%"
                            precision={1}
                            prefix={<LineChartOutlined />}
                        />
                    </Card>
                </Col>
            </Row>

            {/* Error Alert */}
            {stats.error > 0 && (
                <Alert
                    message={`${stats.error} robot(s) have errors that need attention`}
                    type="error"
                    showIcon
                    className="mb-6"
                    action={
                        <Button size="small" danger onClick={() => setStatusFilter('error')}>
                            View Errors
                        </Button>
                    }
                />
            )}

            {/* Filters */}
            <Card className="bg-slate-800/50 border-slate-700 mb-6">
                <div className="flex flex-wrap gap-4">
                    <Input
                        placeholder="Search by name, email, or account..."
                        prefix={<SearchOutlined className="text-slate-400" />}
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-80"
                        allowClear
                    />
                    <Select
                        value={statusFilter}
                        onChange={setStatusFilter}
                        style={{ width: 150 }}
                        placeholder="Filter by status"
                    >
                        <Option value="all">All Status</Option>
                        <Option value="running">Running</Option>
                        <Option value="stopped">Stopped</Option>
                        <Option value="paused">Paused</Option>
                        <Option value="error">Error</Option>
                    </Select>
                </div>
            </Card>

            {/* Table */}
            <Card className="bg-slate-800/50 border-slate-700">
                <Table
                    columns={columns}
                    dataSource={filteredRobots}
                    rowKey="id"
                    loading={loading}
                    pagination={{
                        pageSize: 10,
                        showSizeChanger: true,
                        showTotal: (total) => `Total ${total} robots`,
                    }}
                    className="robot-table"
                />
            </Card>

            {/* Robot Detail Modal */}
            <Modal
                title={
                    <div className="flex items-center gap-3">
                        <Avatar icon={<RobotOutlined />} className="bg-emerald-500" />
                        <div>
                            <span className="text-lg font-semibold">{selectedRobot?.userName}'s Robot</span>
                            <div className="text-sm text-slate-400">Account: {selectedRobot?.accountLogin}</div>
                        </div>
                    </div>
                }
                open={detailModalOpen}
                onCancel={() => setDetailModalOpen(false)}
                footer={[
                    <Button key="message" icon={<MessageOutlined />}>
                        Message Client
                    </Button>,
                    <Button key="terminal" icon={<DesktopOutlined />} type="primary">
                        View Terminal
                    </Button>,
                ]}
                width={800}
            >
                {selectedRobot && (
                    <Tabs defaultActiveKey="overview">
                        <TabPane tab="Overview" key="overview">
                            <Row gutter={[16, 16]}>
                                <Col span={8}>
                                    <Card size="small" className="bg-slate-100 dark:bg-slate-800">
                                        <Statistic
                                            title="Balance"
                                            value={selectedRobot.balance}
                                            prefix="$"
                                        />
                                    </Card>
                                </Col>
                                <Col span={8}>
                                    <Card size="small" className="bg-slate-100 dark:bg-slate-800">
                                        <Statistic
                                            title="Equity"
                                            value={selectedRobot.equity}
                                            prefix="$"
                                            valueStyle={{ color: '#10b981' }}
                                        />
                                    </Card>
                                </Col>
                                <Col span={8}>
                                    <Card size="small" className="bg-slate-100 dark:bg-slate-800">
                                        <Statistic
                                            title="Profit/Loss"
                                            value={selectedRobot.profit}
                                            prefix={selectedRobot.profit >= 0 ? '+$' : '-$'}
                                            valueStyle={{ color: selectedRobot.profit >= 0 ? '#10b981' : '#ef4444' }}
                                        />
                                    </Card>
                                </Col>
                            </Row>

                            <div className="mt-4 p-4 bg-slate-100 dark:bg-slate-800 rounded-lg">
                                <Title level={5}>Configuration</Title>
                                <Row gutter={16}>
                                    <Col span={6}>
                                        <Text className="text-slate-500">Risk:</Text>
                                        <Text strong className="ml-2">{selectedRobot.config.riskPerTrade}%</Text>
                                    </Col>
                                    <Col span={6}>
                                        <Text className="text-slate-500">Pairs:</Text>
                                        <Text strong className="ml-2">{(selectedRobot.config.pairs || []).join(', ')}</Text>
                                    </Col>
                                    <Col span={6}>
                                        <Text className="text-slate-500">Max Trades:</Text>
                                        <Text strong className="ml-2">{selectedRobot.config.maxDailyTrades}</Text>
                                    </Col>
                                </Row>
                            </div>
                        </TabPane>
                        <TabPane tab="Trade History" key="history">
                            <Paragraph className="text-slate-400">
                                Trade history will be displayed here...
                            </Paragraph>
                        </TabPane>
                        <TabPane tab="Logs" key="logs">
                            <Paragraph className="text-slate-400">
                                Robot execution logs will be displayed here...
                            </Paragraph>
                        </TabPane>
                    </Tabs>
                )}
            </Modal>
        </div>
    );
};

export default RobotMonitoringPage;

