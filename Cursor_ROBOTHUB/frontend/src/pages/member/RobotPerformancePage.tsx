/**
 * Robot Performance Page
 * Analytics and metrics
 */
import React, { useState } from 'react';
import { Card, Row, Col, Statistic, Button, Progress } from 'antd';
import {
    ArrowLeftOutlined,
    ThunderboltOutlined,
    TrophyOutlined,
    RiseOutlined,
    FallOutlined,
    AreaChartOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const RobotPerformancePage: React.FC = () => {
    const navigate = useNavigate();

    return (
        <div className="robot-performance-page max-w-6xl mx-auto">
            <div className="mb-8">
                <Button
                    icon={<ArrowLeftOutlined />}
                    onClick={() => navigate('/robot')}
                    className="mb-4 text-slate-400 hover:text-white border-transparent bg-transparent pl-0"
                >
                    Back to Robot
                </Button>

                <div className="flex items-center gap-3 mb-2">
                    <div className="h-10 w-10 bg-purple-500/10 rounded-lg flex items-center justify-center border border-purple-500/20">
                        <AreaChartOutlined className="text-xl text-purple-500" />
                    </div>
                    <h1 className="text-2xl font-semibold text-white m-0">
                        Performance Analytics
                    </h1>
                </div>
                <p className="text-slate-400 ml-14">
                    Detailed metrics and execution analysis
                </p>
            </div>

            {/* Performance Stats */}
            <Row gutter={[20, 20]} className="mb-8">
                <Col xs={24} sm={12} md={6}>
                    <Card className="glass-card !border-slate-800 h-full">
                        <Statistic
                            title={<span className="text-slate-500 text-xs uppercase tracking-wider font-semibold">Total Trades</span>}
                            value={247}
                            prefix={<ThunderboltOutlined className="text-blue-500 mr-2" />}
                            valueStyle={{ color: '#fff', fontWeight: 600 }}
                        />
                    </Card>
                </Col>

                <Col xs={24} sm={12} md={6}>
                    <Card className="glass-card !border-slate-800 h-full">
                        <Statistic
                            title={<span className="text-slate-500 text-xs uppercase tracking-wider font-semibold">Win Rate</span>}
                            value={68.5}
                            suffix="%"
                            prefix={<TrophyOutlined className="text-amber-500 mr-2" />}
                            valueStyle={{ color: '#fff', fontWeight: 600 }}
                        />
                    </Card>
                </Col>

                <Col xs={24} sm={12} md={6}>
                    <Card className="glass-card !border-slate-800 h-full">
                        <Statistic
                            title={<span className="text-slate-500 text-xs uppercase tracking-wider font-semibold">Net Profit</span>}
                            value={2847.50}
                            precision={2}
                            prefix={<RiseOutlined className="text-emerald-500 mr-2" />}
                            suffix="USD"
                            valueStyle={{ color: '#10b981', fontWeight: 600 }}
                        />
                    </Card>
                </Col>

                <Col xs={24} sm={12} md={6}>
                    <Card className="glass-card !border-slate-800 h-full">
                        <Statistic
                            title={<span className="text-slate-500 text-xs uppercase tracking-wider font-semibold">Max Drawdown</span>}
                            value={8.2}
                            precision={1}
                            prefix={<FallOutlined className="text-red-500 mr-2" />}
                            suffix="%"
                            valueStyle={{ color: '#ef4444', fontWeight: 600 }}
                        />
                    </Card>
                </Col>
            </Row>

            {/* Detailed Metrics */}
            <Row gutter={[24, 24]}>
                <Col xs={24} md={12}>
                    <Card
                        className="glass-card !border-slate-800 h-full"
                        title={<span className="text-white font-medium">Profit Analaysis</span>}
                    >
                        <div className="space-y-6">
                            <div>
                                <div className="flex justify-between mb-2 text-sm">
                                    <span className="text-slate-400">Average Win</span>
                                    <span className="text-emerald-400 font-medium">+$42.30</span>
                                </div>
                                <Progress percent={75} strokeColor="#10b981" trailColor="#1e293b" showInfo={false} size="small" />
                            </div>

                            <div>
                                <div className="flex justify-between mb-2 text-sm">
                                    <span className="text-slate-400">Average Loss</span>
                                    <span className="text-red-400 font-medium">-$18.50</span>
                                </div>
                                <Progress percent={35} strokeColor="#ef4444" trailColor="#1e293b" showInfo={false} size="small" />
                            </div>

                            <div>
                                <div className="flex justify-between mb-2 text-sm">
                                    <span className="text-slate-400">Profit Factor</span>
                                    <span className="text-blue-400 font-medium">2.28</span>
                                </div>
                                <Progress percent={90} strokeColor="#3b82f6" trailColor="#1e293b" showInfo={false} size="small" />
                            </div>
                        </div>
                    </Card>
                </Col>

                <Col xs={24} md={12}>
                    <Card
                        className="glass-card !border-slate-800 h-full"
                        title={<span className="text-white font-medium">Execution Quality</span>}
                    >
                        <div className="space-y-4">
                            <div className="flex justify-between items-center p-3 bg-slate-900/30 rounded-lg">
                                <span className="text-slate-400 text-sm">Avg Execution Time</span>
                                <span className="text-emerald-400 font-mono font-medium">45ms</span>
                            </div>

                            <div className="flex justify-between items-center p-3 bg-slate-900/30 rounded-lg">
                                <span className="text-slate-400 text-sm">Slippage Average</span>
                                <span className="text-blue-400 font-mono font-medium">0.8 pips</span>
                            </div>

                            <div className="flex justify-between items-center p-3 bg-slate-900/30 rounded-lg">
                                <span className="text-slate-400 text-sm">Trade Success Rate</span>
                                <span className="text-emerald-400 font-mono font-medium">98.5%</span>
                            </div>

                            <div className="flex justify-between items-center p-3 bg-slate-900/30 rounded-lg">
                                <span className="text-slate-400 text-sm">Connection Uptime</span>
                                <span className="text-emerald-400 font-mono font-medium">99.9%</span>
                            </div>
                        </div>
                    </Card>
                </Col>
            </Row>
        </div>
    );
};

export default RobotPerformancePage;
