/**
 * Robot Parameter Editor
 * Visual editor for safe robot parameters
 */
import React, { useState } from 'react';
import { Card, Slider, Select, Switch, InputNumber, Button, Form, message, Tooltip } from 'antd';
import {
    InfoCircleOutlined,
    LockOutlined,
    UnlockOutlined,
    ReloadOutlined,
} from '@ant-design/icons';

const { Option } = Select;

interface RobotParameterEditorProps {
    config: any;
    onSave: (config: any) => Promise<void>;
    loading?: boolean;
}

const RobotParameterEditor: React.FC<RobotParameterEditorProps> = ({
    config,
    onSave,
    loading = false,
}) => {
    const [form] = Form.useForm();
    const [saving, setSaving] = useState(false);
    const [changed, setChanged] = useState(false);

    const handleSave = async () => {
        try {
            const values = await form.validateFields();
            setSaving(true);
            await onSave(values);
            setChanged(false);
            message.success('Configuration saved successfully');
        } catch (error: any) {
            message.error(error.message || 'Failed to save configuration');
        } finally {
            setSaving(false);
        }
    };

    const handleReset = () => {
        form.resetFields();
        setChanged(false);
    };

    const handleValuesChange = () => {
        setChanged(true);
    };

    return (
        <div className="robot-parameter-editor">
            <Form
                form={form}
                layout="vertical"
                initialValues={config}
                onValuesChange={handleValuesChange}
            >
                {/* Risk Management */}
                <Card className="glass-card mb-6 !border-slate-800" title={
                    <div className="flex items-center gap-2">
                        <span className="text-white">Risk Management</span>
                        <UnlockOutlined className="text-emerald-400" />
                    </div>
                }>
                    <Form.Item
                        name="risk_per_trade"
                        label={
                            <div className="flex items-center gap-2">
                                <span className="text-slate-300">Risk per Trade (%)</span>
                                <Tooltip title="Percentage of your account balance to risk on each trade">
                                    <InfoCircleOutlined className="text-slate-500" />
                                </Tooltip>
                            </div>
                        }
                    >
                        <Slider
                            min={0.25}
                            max={2.0}
                            step={0.25}
                            marks={{
                                0.25: '0.25%',
                                0.5: '0.5%',
                                1: '1%',
                                1.5: '1.5%',
                                2: '2%',
                            }}
                            tooltip={{ formatter: (value) => `${value}%` }}
                        />
                    </Form.Item>

                    <Form.Item
                        name="max_daily_trades"
                        label={
                            <div className="flex items-center gap-2">
                                <span className="text-slate-300">Max Trades per Day</span>
                                <Tooltip title="Maximum number of trades the robot can open per day">
                                    <InfoCircleOutlined className="text-slate-500" />
                                </Tooltip>
                            </div>
                        }
                    >
                        <InputNumber
                            min={1}
                            max={10}
                            className="w-full !bg-slate-900/50 !border-slate-700"
                        />
                    </Form.Item>

                    <Form.Item
                        name="max_drawdown"
                        label={
                            <div className="flex items-center gap-2">
                                <span className="text-slate-300">Max Drawdown (%)</span>
                                <Tooltip title="Maximum allowed account drawdown before robot stops">
                                    <InfoCircleOutlined className="text-slate-500" />
                                </Tooltip>
                            </div>
                        }
                    >
                        <Slider
                            min={5}
                            max={30}
                            step={1}
                            marks={{
                                5: '5%',
                                10: '10%',
                                20: '20%',
                                30: '30%',
                            }}
                            tooltip={{ formatter: (value) => `${value}%` }}
                        />
                    </Form.Item>
                </Card>

                {/* Trading Settings */}
                <Card className="glass-card mb-6 !border-slate-800" title={
                    <div className="flex items-center gap-2">
                        <span className="text-white">Trading Settings</span>
                        <UnlockOutlined className="text-emerald-400" />
                    </div>
                }>
                    <Form.Item
                        name="timeframe"
                        label={<span className="text-slate-300">Timeframe</span>}
                    >
                        <Select size="large">
                            <Option value="M5">M5 (5 minutes)</Option>
                            <Option value="M15">M15 (15 minutes)</Option>
                            <Option value="M30">M30 (30 minutes)</Option>
                            <Option value="H1">H1 (1 hour)</Option>
                            <Option value="H4">H4 (4 hours)</Option>
                        </Select>
                    </Form.Item>

                    <Form.Item
                        name="trading_pairs"
                        label={<span className="text-slate-300">Trading Symbols</span>}
                    >
                        <Select mode="multiple" size="large" placeholder="Select symbols">
                            <Option value="XAUUSD">XAUUSD (Gold)</Option>
                            <Option value="XAGUSD">XAGUSD (Silver)</Option>
                            <Option value="EURUSD">EURUSD</Option>
                            <Option value="GBPUSD">GBPUSD</Option>
                        </Select>
                    </Form.Item>

                    <div className="bg-slate-800/50  p-4 rounded-xl mb-4">
                        <Form.Item
                            name="trailing_stop"
                            valuePropName="checked"
                            className="!mb-2"
                        >
                            <div className="flex items-center justify-between">
                                <span className="text-slate-300">Trailing Stop</span>
                                <Switch />
                            </div>
                        </Form.Item>

                        <Form.Item
                            name="trailing_stop_distance"
                            label={<span className="text-slate-400 text-sm">Distance (pips)</span>}
                            className="!mb-0"
                        >
                            <InputNumber
                                min={5}
                                max={50}
                                placeholder="20"
                                className="w-full !bg-slate-900 !border-slate-700"
                                addonAfter={<span className="text-slate-400">pips</span>}
                            />
                        </Form.Item>
                    </div>

                    <div className="bg-slate-800/50 p-4 rounded-xl">
                        <Form.Item
                            name="news_filter"
                            valuePropName="checked"
                            className="!mb-0"
                        >
                            <div className="flex items-center justify-between">
                                <div>
                                    <div className="text-slate-300">News Filter</div>
                                    <div className="text-slate-500 text-xs">Pause trading during high-impact news</div>
                                </div>
                                <Switch />
                            </div>
                        </Form.Item>
                    </div>
                </Card>

                {/* Locked Parameters */}
                <Card className="glass-card mb-6 !border-slate-800 !bg-slate-900/30" title={
                    <div className="flex items-center gap-2">
                        <span className="text-slate-500">Protected Strategy Parameters</span>
                        <LockOutlined className="text-slate-500" />
                    </div>
                }>
                    <div className="text-slate-500 text-sm space-y-2">
                        <p>🔒 Entry Logic - Proprietary algorithm</p>
                        <p>🔒 Exit Logic - Optimized exit strategy</p>
                        <p>🔒 Position Sizing - Internal risk calculator</p>
                        <p>🔒 Technical Indicators - EMA, RSI parameters</p>
                        <p className="text-xs mt-4">
                            These parameters are locked to protect the strategy integrity and ensure optimal performance.
                        </p>
                    </div>
                </Card>

                {/* Action Buttons */}
                <div className="flex gap-4">
                    <Button
                        onClick={handleReset}
                        icon={<ReloadOutlined />}
                        disabled={!changed}
                        size="large"
                    >
                        Reset
                    </Button>
                    <Button
                        type="primary"
                        onClick={handleSave}
                        loading={saving || loading}
                        disabled={!changed}
                        size="large"
                        className="btn-primary-glow flex-1"
                    >
                        Save Configuration
                    </Button>
                </div>
            </Form>
        </div>
    );
};

export default RobotParameterEditor;
