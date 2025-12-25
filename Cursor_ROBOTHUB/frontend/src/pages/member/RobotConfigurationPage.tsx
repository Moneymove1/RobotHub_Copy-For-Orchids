/**
 * Robot Configuration Page (Separate)
 * Only parameters, no chart
 */
import React, { useState, useEffect } from 'react';
import { Card, Button, message, Space } from 'antd';
import { ArrowLeftOutlined, SaveOutlined, ReloadOutlined, SettingOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import RobotParameterEditor from '../../components/robot/RobotParameterEditor';
import { apiService } from '../../services/api';

const RobotConfigurationPage: React.FC = () => {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(false);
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

    useEffect(() => {
        loadConfig();
    }, []);

    const loadConfig = async () => {
        try {
            const response = await apiService.get('/my-robot');
            if (response.data.has_robot) {
                setConfig(response.data.robot.config);
            }
        } catch (error) {
            console.error('Failed to load config:', error);
        }
    };

    const handleSave = async (newConfig: any) => {
        try {
            await apiService.patch('/my-robot/config', { config: newConfig });
            setConfig(newConfig);
            message.success('Configuration saved successfully');
        } catch (error: any) {
            message.error(error.response?.data?.detail || 'Failed to save');
            throw error;
        }
    };

    return (
        <div className="robot-configuration-page max-w-4xl mx-auto">
            {/* Header */}
            <div className="mb-8">
                <Button
                    icon={<ArrowLeftOutlined />}
                    onClick={() => navigate('/robot')}
                    className="mb-4 text-slate-400 hover:text-white border-transparent bg-transparent pl-0"
                >
                    Back to Robot
                </Button>

                <div className="flex items-center gap-3 mb-2">
                    <div className="h-10 w-10 bg-blue-500/10 rounded-lg flex items-center justify-center border border-blue-500/20">
                        <SettingOutlined className="text-xl text-blue-500" />
                    </div>
                    <h1 className="text-2xl font-semibold text-white m-0">
                        System Configuration
                    </h1>
                </div>
                <p className="text-slate-400 ml-14">
                    Adjust safe parameters to customize your trading strategy
                </p>
            </div>

            {/* Configuration Editor */}
            <RobotParameterEditor
                config={config}
                onSave={handleSave}
                loading={loading}
            />
        </div>
    );
};

export default RobotConfigurationPage;
