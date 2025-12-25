/**
 * Robot Configuration Buttons Component
 * Interactive buttons for modifying robot parameters
 * Each button opens a modal with relevant settings
 */
import React, { useState } from 'react';
import {
    Button,
    Modal,
    Slider,
    Select,
    InputNumber,
    Form,
    Switch,
    Tooltip,
    Space,
    Typography,
    Divider,
    Alert,
    Tag,
    Radio
} from 'antd';
import {
    SettingOutlined,
    ThunderboltOutlined,
    ClockCircleOutlined,
    SwapOutlined,
    AimOutlined,
    SafetyOutlined,
    LockOutlined,
    InfoCircleOutlined
} from '@ant-design/icons';

const { Text, Title } = Typography;
const { Option } = Select;

// Robot configuration interface
export interface RobotConfig {
    riskPercent: number;
    timeframe: string;
    maxTrades: number;
    symbol: string;
    stopLoss: number;
    takeProfit: number;
    trailingStop: boolean;
    trailingStopPips: number;
    newsFilter: boolean;
    sessionFilter: boolean;
    tradingSession: string;
    breakEven: boolean;
    breakEvenPips: number;
    partialClose: boolean;
    partialClosePercent: number;
}

interface ConfigButtonsProps {
    initialConfig: RobotConfig;
    onConfigChange: (config: RobotConfig) => void;
    disabled?: boolean;
    compact?: boolean;
}

// Default configuration
export const DEFAULT_CONFIG: RobotConfig = {
    riskPercent: 1.0,
    timeframe: 'M15',
    maxTrades: 5,
    symbol: 'XAUUSD',
    stopLoss: 20,
    takeProfit: 40,
    trailingStop: true,
    trailingStopPips: 15,
    newsFilter: true,
    sessionFilter: true,
    tradingSession: 'london_ny',
    breakEven: true,
    breakEvenPips: 10,
    partialClose: false,
    partialClosePercent: 50
};

// Available timeframes
const TIMEFRAMES = [
    { value: 'M1', label: '1 Minute', description: 'Scalping' },
    { value: 'M5', label: '5 Minutes', description: 'Scalping' },
    { value: 'M15', label: '15 Minutes', description: 'Intraday' },
    { value: 'M30', label: '30 Minutes', description: 'Intraday' },
    { value: 'H1', label: '1 Hour', description: 'Swing' },
    { value: 'H4', label: '4 Hours', description: 'Swing' },
    { value: 'D1', label: 'Daily', description: 'Position' },
    { value: 'W1', label: 'Weekly', description: 'Position' }
];

// Available symbols
const SYMBOLS = [
    { value: 'XAUUSD', label: 'XAUUSD (Gold)', category: 'Metals' },
    { value: 'XAGUSD', label: 'XAGUSD (Silver)', category: 'Metals' },
    { value: 'EURUSD', label: 'EUR/USD', category: 'Major' },
    { value: 'GBPUSD', label: 'GBP/USD', category: 'Major' },
    { value: 'USDJPY', label: 'USD/JPY', category: 'Major' },
    { value: 'USDCAD', label: 'USD/CAD', category: 'Major' },
    { value: 'AUDUSD', label: 'AUD/USD', category: 'Major' },
    { value: 'NZDUSD', label: 'NZD/USD', category: 'Major' },
    { value: 'EURGBP', label: 'EUR/GBP', category: 'Cross' },
    { value: 'GBPJPY', label: 'GBP/JPY', category: 'Cross' },
    { value: 'EURJPY', label: 'EUR/JPY', category: 'Cross' },
    { value: 'BTCUSD', label: 'BTC/USD', category: 'Crypto' },
    { value: 'ETHUSD', label: 'ETH/USD', category: 'Crypto' }
];

// Trading sessions
const TRADING_SESSIONS = [
    { value: 'all', label: 'All Sessions (24/7)' },
    { value: 'london', label: 'London Session (08:00-16:00 GMT)' },
    { value: 'ny', label: 'New York Session (13:00-21:00 GMT)' },
    { value: 'london_ny', label: 'London + NY Overlap (13:00-16:00 GMT)' },
    { value: 'asian', label: 'Asian Session (00:00-08:00 GMT)' }
];

const ConfigButtons: React.FC<ConfigButtonsProps> = ({
    initialConfig,
    onConfigChange,
    disabled = false,
    compact = false
}) => {
    const [config, setConfig] = useState<RobotConfig>(initialConfig);
    const [activeModal, setActiveModal] = useState<string | null>(null);
    const [tempConfig, setTempConfig] = useState<RobotConfig>(initialConfig);

    const openModal = (modalType: string) => {
        setTempConfig({ ...config });
        setActiveModal(modalType);
    };

    const closeModal = () => {
        setActiveModal(null);
    };

    const saveAndClose = () => {
        setConfig(tempConfig);
        onConfigChange(tempConfig);
        closeModal();
    };

    const applyRecommended = (type: string) => {
        switch (type) {
            case 'risk':
                setTempConfig({
                    ...tempConfig,
                    riskPercent: 1.0,
                    stopLoss: 20,
                    takeProfit: 40,
                    trailingStop: true,
                    trailingStopPips: 15
                });
                break;
            case 'timeframe':
                setTempConfig({
                    ...tempConfig,
                    timeframe: 'M15',
                    sessionFilter: true,
                    tradingSession: 'london_ny'
                });
                break;
        }
    };

    // Risk Configuration Modal
    const RiskModal = () => (
        <Modal
            title={
                <div className="flex items-center gap-2">
                    <SafetyOutlined className="text-amber-500" />
                    <span>Risk Management</span>
                </div>
            }
            open={activeModal === 'risk'}
            onOk={saveAndClose}
            onCancel={closeModal}
            okText="Apply Changes"
            width={500}
        >
            <Alert
                message="Risk per trade affects lot size calculation"
                type="info"
                showIcon
                className="mb-6"
            />

            <Form layout="vertical">
                <Form.Item label="Risk Per Trade (%)">
                    <div className="flex items-center gap-4">
                        <Slider
                            min={0.1}
                            max={5}
                            step={0.1}
                            value={tempConfig.riskPercent}
                            onChange={(value) => setTempConfig({ ...tempConfig, riskPercent: value })}
                            className="flex-1"
                            marks={{
                                0.5: '0.5%',
                                1: '1%',
                                2: '2%',
                                5: '5%'
                            }}
                        />
                        <InputNumber
                            min={0.1}
                            max={10}
                            step={0.1}
                            value={tempConfig.riskPercent}
                            onChange={(value) => setTempConfig({ ...tempConfig, riskPercent: value || 1 })}
                            formatter={(value) => `${value}%`}
                            parser={(value) => parseFloat(value?.replace('%', '') || '1')}
                            style={{ width: 80 }}
                        />
                    </div>
                    <Text className="text-slate-500 text-xs mt-1 block">
                        Recommended: 0.5% - 2% per trade for conservative risk management
                    </Text>
                </Form.Item>

                <Divider />

                <Form.Item label="Stop Loss (pips)">
                    <InputNumber
                        min={5}
                        max={200}
                        value={tempConfig.stopLoss}
                        onChange={(value) => setTempConfig({ ...tempConfig, stopLoss: value || 20 })}
                        className="w-full"
                        addonAfter="pips"
                    />
                </Form.Item>

                <Form.Item label="Take Profit (pips)">
                    <InputNumber
                        min={10}
                        max={500}
                        value={tempConfig.takeProfit}
                        onChange={(value) => setTempConfig({ ...tempConfig, takeProfit: value || 40 })}
                        className="w-full"
                        addonAfter="pips"
                    />
                    <Text className="text-slate-500 text-xs mt-1 block">
                        Risk/Reward Ratio: 1:{(tempConfig.takeProfit / tempConfig.stopLoss).toFixed(1)}
                    </Text>
                </Form.Item>

                <Divider />

                <Form.Item label="Trailing Stop">
                    <div className="flex items-center gap-4">
                        <Switch
                            checked={tempConfig.trailingStop}
                            onChange={(checked) => setTempConfig({ ...tempConfig, trailingStop: checked })}
                        />
                        <Text>{tempConfig.trailingStop ? 'Enabled' : 'Disabled'}</Text>
                    </div>
                    {tempConfig.trailingStop && (
                        <div className="mt-3">
                            <InputNumber
                                min={5}
                                max={100}
                                value={tempConfig.trailingStopPips}
                                onChange={(value) => setTempConfig({ ...tempConfig, trailingStopPips: value || 15 })}
                                addonAfter="pips"
                            />
                        </div>
                    )}
                </Form.Item>

                <Form.Item label="Break Even">
                    <div className="flex items-center gap-4">
                        <Switch
                            checked={tempConfig.breakEven}
                            onChange={(checked) => setTempConfig({ ...tempConfig, breakEven: checked })}
                        />
                        <Text>{tempConfig.breakEven ? 'Enabled' : 'Disabled'}</Text>
                    </div>
                    {tempConfig.breakEven && (
                        <div className="mt-3">
                            <Text className="text-slate-500 text-xs">Move SL to entry after:</Text>
                            <InputNumber
                                min={5}
                                max={50}
                                value={tempConfig.breakEvenPips}
                                onChange={(value) => setTempConfig({ ...tempConfig, breakEvenPips: value || 10 })}
                                addonAfter="pips profit"
                                className="mt-1"
                            />
                        </div>
                    )}
                </Form.Item>

                <Button
                    type="dashed"
                    block
                    onClick={() => applyRecommended('risk')}
                    className="mt-4"
                >
                    <ThunderboltOutlined /> Apply Recommended Settings
                </Button>
            </Form>
        </Modal>
    );

    // Timeframe Configuration Modal
    const TimeframeModal = () => (
        <Modal
            title={
                <div className="flex items-center gap-2">
                    <ClockCircleOutlined className="text-blue-500" />
                    <span>Timeframe & Session</span>
                </div>
            }
            open={activeModal === 'timeframe'}
            onOk={saveAndClose}
            onCancel={closeModal}
            okText="Apply Changes"
            width={500}
        >
            <Form layout="vertical">
                <Form.Item label="Trading Timeframe">
                    <Radio.Group
                        value={tempConfig.timeframe}
                        onChange={(e) => setTempConfig({ ...tempConfig, timeframe: e.target.value })}
                        className="w-full"
                    >
                        <div className="grid grid-cols-4 gap-2">
                            {TIMEFRAMES.map(tf => (
                                <Radio.Button
                                    key={tf.value}
                                    value={tf.value}
                                    className="text-center"
                                >
                                    <div>
                                        <div className="font-medium">{tf.value}</div>
                                        <div className="text-xs opacity-60">{tf.description}</div>
                                    </div>
                                </Radio.Button>
                            ))}
                        </div>
                    </Radio.Group>
                </Form.Item>

                <Divider />

                <Form.Item label="Session Filter">
                    <div className="flex items-center gap-4 mb-3">
                        <Switch
                            checked={tempConfig.sessionFilter}
                            onChange={(checked) => setTempConfig({ ...tempConfig, sessionFilter: checked })}
                        />
                        <Text>{tempConfig.sessionFilter ? 'Only trade during selected session' : 'Trade 24/7'}</Text>
                    </div>
                    {tempConfig.sessionFilter && (
                        <Select
                            value={tempConfig.tradingSession}
                            onChange={(value) => setTempConfig({ ...tempConfig, tradingSession: value })}
                            className="w-full"
                        >
                            {TRADING_SESSIONS.map(session => (
                                <Option key={session.value} value={session.value}>
                                    {session.label}
                                </Option>
                            ))}
                        </Select>
                    )}
                </Form.Item>

                <Form.Item label="News Filter">
                    <div className="flex items-center gap-4">
                        <Switch
                            checked={tempConfig.newsFilter}
                            onChange={(checked) => setTempConfig({ ...tempConfig, newsFilter: checked })}
                        />
                        <Text>{tempConfig.newsFilter ? 'Pause trading during high-impact news' : 'Ignore news events'}</Text>
                    </div>
                    <Text className="text-slate-500 text-xs mt-1 block">
                        Recommended to enable for reduced volatility risk
                    </Text>
                </Form.Item>

                <Button
                    type="dashed"
                    block
                    onClick={() => applyRecommended('timeframe')}
                    className="mt-4"
                >
                    <ThunderboltOutlined /> Apply Recommended Settings
                </Button>
            </Form>
        </Modal>
    );

    // Max Trades Modal
    const MaxTradesModal = () => (
        <Modal
            title={
                <div className="flex items-center gap-2">
                    <SwapOutlined className="text-purple-500" />
                    <span>Trade Limits</span>
                </div>
            }
            open={activeModal === 'maxTrades'}
            onOk={saveAndClose}
            onCancel={closeModal}
            okText="Apply Changes"
            width={450}
        >
            <Form layout="vertical">
                <Form.Item label="Maximum Simultaneous Trades">
                    <Slider
                        min={1}
                        max={10}
                        value={tempConfig.maxTrades}
                        onChange={(value) => setTempConfig({ ...tempConfig, maxTrades: value })}
                        marks={{
                            1: '1',
                            3: '3',
                            5: '5',
                            10: '10'
                        }}
                    />
                    <div className="text-center mt-2">
                        <Tag color="blue" className="text-lg px-4 py-1">
                            {tempConfig.maxTrades} trades max
                        </Tag>
                    </div>
                    <Text className="text-slate-500 text-xs mt-3 block">
                        Limits the number of positions the robot can hold at once. 
                        Lower values = more conservative.
                    </Text>
                </Form.Item>

                <Divider />

                <Form.Item label="Partial Close (Advanced)">
                    <div className="flex items-center gap-4 mb-3">
                        <Switch
                            checked={tempConfig.partialClose}
                            onChange={(checked) => setTempConfig({ ...tempConfig, partialClose: checked })}
                        />
                        <Text>{tempConfig.partialClose ? 'Enabled' : 'Disabled'}</Text>
                    </div>
                    {tempConfig.partialClose && (
                        <div className="mt-3">
                            <Text className="text-slate-500 text-xs mb-2 block">
                                Close portion of position at first target:
                            </Text>
                            <Slider
                                min={25}
                                max={75}
                                step={25}
                                value={tempConfig.partialClosePercent}
                                onChange={(value) => setTempConfig({ ...tempConfig, partialClosePercent: value })}
                                marks={{
                                    25: '25%',
                                    50: '50%',
                                    75: '75%'
                                }}
                            />
                        </div>
                    )}
                </Form.Item>
            </Form>
        </Modal>
    );

    // Symbol Selection Modal
    const SymbolModal = () => (
        <Modal
            title={
                <div className="flex items-center gap-2">
                    <AimOutlined className="text-emerald-500" />
                    <span>Trading Symbol</span>
                </div>
            }
            open={activeModal === 'symbol'}
            onOk={saveAndClose}
            onCancel={closeModal}
            okText="Apply Changes"
            width={500}
        >
            <Alert
                message="Gold (XAUUSD) is optimized for this robot"
                description="The trading strategy is specifically designed for Gold. Other symbols may have different performance."
                type="warning"
                showIcon
                className="mb-6"
            />

            <Form layout="vertical">
                <Form.Item label="Primary Trading Symbol">
                    <Select
                        value={tempConfig.symbol}
                        onChange={(value) => setTempConfig({ ...tempConfig, symbol: value })}
                        size="large"
                        className="w-full"
                    >
                        {Object.entries(
                            SYMBOLS.reduce((acc, s) => {
                                if (!acc[s.category]) acc[s.category] = [];
                                acc[s.category].push(s);
                                return acc;
                            }, {} as Record<string, typeof SYMBOLS>)
                        ).map(([category, symbols]) => (
                            <Select.OptGroup key={category} label={category}>
                                {symbols.map(s => (
                                    <Option key={s.value} value={s.value}>
                                        <div className="flex justify-between items-center">
                                            <span>{s.label}</span>
                                            {s.value === 'XAUUSD' && (
                                                <Tag color="green" className="m-0 ml-2">Optimized</Tag>
                                            )}
                                        </div>
                                    </Option>
                                ))}
                            </Select.OptGroup>
                        ))}
                    </Select>
                </Form.Item>

                <div className="bg-slate-100 dark:bg-slate-800 rounded-lg p-4 mt-4">
                    <Title level={5} className="!mb-2">Symbol Info</Title>
                    <div className="grid grid-cols-2 gap-2 text-sm">
                        <div>
                            <Text className="text-slate-500">Selected:</Text>
                            <Text className="ml-2 font-medium">{tempConfig.symbol}</Text>
                        </div>
                        <div>
                            <Text className="text-slate-500">Category:</Text>
                            <Text className="ml-2">
                                {SYMBOLS.find(s => s.value === tempConfig.symbol)?.category || 'Unknown'}
                            </Text>
                        </div>
                    </div>
                </div>
            </Form>
        </Modal>
    );

    // Button styles based on compact mode
    const buttonClass = compact 
        ? "min-w-[80px] h-[50px]" 
        : "min-w-[110px] h-[60px]";

    return (
        <div className="config-buttons">
            <Space wrap size="middle">
                {/* Risk Button */}
                <Tooltip title="Configure risk management settings">
                    <Button
                        type="primary"
                        onClick={() => openModal('risk')}
                        disabled={disabled}
                        className={`${buttonClass} flex flex-col items-center justify-center bg-amber-500 hover:bg-amber-600 border-0`}
                    >
                        <SafetyOutlined className="text-lg" />
                        <span className="text-xs mt-1">{config.riskPercent}% Risk</span>
                    </Button>
                </Tooltip>

                {/* Timeframe Button */}
                <Tooltip title="Set trading timeframe and session">
                    <Button
                        type="primary"
                        onClick={() => openModal('timeframe')}
                        disabled={disabled}
                        className={`${buttonClass} flex flex-col items-center justify-center bg-blue-500 hover:bg-blue-600 border-0`}
                    >
                        <ClockCircleOutlined className="text-lg" />
                        <span className="text-xs mt-1">{config.timeframe}</span>
                    </Button>
                </Tooltip>

                {/* Max Trades Button */}
                <Tooltip title="Set maximum simultaneous trades">
                    <Button
                        type="primary"
                        onClick={() => openModal('maxTrades')}
                        disabled={disabled}
                        className={`${buttonClass} flex flex-col items-center justify-center bg-purple-500 hover:bg-purple-600 border-0`}
                    >
                        <SwapOutlined className="text-lg" />
                        <span className="text-xs mt-1">{config.maxTrades} Max</span>
                    </Button>
                </Tooltip>

                {/* Symbol Button */}
                <Tooltip title="Select trading symbol">
                    <Button
                        type="primary"
                        onClick={() => openModal('symbol')}
                        disabled={disabled}
                        className={`${buttonClass} flex flex-col items-center justify-center bg-emerald-500 hover:bg-emerald-600 border-0`}
                    >
                        <AimOutlined className="text-lg" />
                        <span className="text-xs mt-1">{config.symbol}</span>
                    </Button>
                </Tooltip>

                {/* Advanced Settings Button (locked) */}
                <Tooltip title="Advanced settings (locked by admin)">
                    <Button
                        disabled
                        className={`${buttonClass} flex flex-col items-center justify-center`}
                    >
                        <LockOutlined className="text-lg text-slate-500" />
                        <span className="text-xs mt-1 text-slate-500">Advanced</span>
                    </Button>
                </Tooltip>
            </Space>

            {/* Modals */}
            <RiskModal />
            <TimeframeModal />
            <MaxTradesModal />
            <SymbolModal />
        </div>
    );
};

export default ConfigButtons;

