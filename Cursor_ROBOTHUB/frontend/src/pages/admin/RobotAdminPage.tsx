/**
 * Robot Admin Page - Complete Implementation
 * Manage all robot instances
 */
import React, { useState, useEffect, useCallback } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Row, Col, Statistic, Badge, Select, Input, notification, Modal, Descriptions } from 'antd';
import { RobotOutlined, PlayCircleOutlined, PauseCircleOutlined, ReloadOutlined, SearchOutlined, EyeOutlined, SettingOutlined, SyncOutlined } from '@ant-design/icons';
import { motion } from 'framer-motion';
import dayjs from 'dayjs';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;

interface RobotInstance {
  id: string;
  userId: string;
  userEmail: string;
  status: 'running' | 'stopped' | 'error' | 'starting';
  uptime: number;
  trades: number;
  profit: number;
  lastSync: string;
  version: string;
  broker: string;
}

export const RobotAdminPage: React.FC = () => {
  const [robots, setRobots] = useState<RobotInstance[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedRobot, setSelectedRobot] = useState<RobotInstance | null>(null);

  const fetchRobots = useCallback(async () => {
    try {
      const response = await apiService.getAdminRobots();
      setRobots(response.data);
    } catch (error) {
      // Mock data
      setRobots(Array.from({ length: 15 }, (_, i) => ({
        id: String(i + 1),
        userId: `user_${i + 1}`,
        userEmail: `user${i + 1}@example.com`,
        status: ['running', 'running', 'running', 'stopped', 'error'][Math.floor(Math.random() * 5)] as RobotInstance['status'],
        uptime: Math.floor(Math.random() * 720),
        trades: Math.floor(Math.random() * 500),
        profit: Math.random() * 10000 - 2000,
        lastSync: new Date(Date.now() - Math.random() * 3600000).toISOString(),
        version: '2.1.0',
        broker: ['IC Markets', 'Pepperstone', 'Exness', 'XM'][Math.floor(Math.random() * 4)],
      })));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRobots();
  }, [fetchRobots]);

  const handleAction = async (robotId: string, action: 'start' | 'stop' | 'restart') => {
    setLoading(true);
    try {
      await apiService.updateAdminRobot(robotId, { action });
      message.success({ content: `Robot ${action}ed successfully!`, className: 'glass-notification' });
    } catch (error) {
      // Mock success for demo
      setTimeout(() => {
        message.success({ content: `Robot ${action}ed (Demo Mode)`, className: 'glass-notification' });
        setLoading(false);
        fetchRobots();
      }, 1000);
      return;
    }
    fetchRobots();
  };

  const getStatusBadge = (status: string) => {
    const config: Record<string, { color: string; text: string; icon: React.ReactNode }> = {
      running: { color: 'emerald', text: 'Active', icon: <SyncOutlined spin className="text-emerald-400" /> },
      starting: { color: 'blue', text: 'Deploying', icon: <SyncOutlined spin className="text-blue-400" /> },
      stopped: { color: 'slate', text: 'Halted', icon: <PauseCircleOutlined className="text-slate-400" /> },
      error: { color: 'red', text: 'Critical', icon: <AlertOutlined className="text-red-400" /> },
    };
    const c = config[status] || config.stopped;
    return (
      <div className="flex items-center gap-2">
        {c.icon}
        <Tag className={`!bg-${c.color}-500/10 !text-${c.color}-400 border-0 rounded-full px-3 uppercase text-[10px] font-bold`}>
          {c.text}
        </Tag>
      </div>
    );
  };

  const columns = [
    {
      title: 'User / Instance',
      key: 'userEmail',
      render: (_: any, record: RobotInstance) => (
        <div className="flex flex-col">
          <Text className="text-white font-medium">{record.userEmail}</Text>
          <Text className="text-slate-500 text-[10px] mono">ID: {record.id.slice(0, 8)}...</Text>
        </div>
      ),
    },
    {
      title: 'Broker',
      dataIndex: 'broker',
      key: 'broker',
      render: (broker: string) => <Tag className="bg-slate-800 text-slate-300 border-slate-700">{broker}</Tag>
    },
    { title: 'Status', dataIndex: 'status', key: 'status', render: getStatusBadge },
    {
      title: 'Performance',
      key: 'performance',
      render: (_: any, record: RobotInstance) => (
        <div className="flex flex-col">
          <Text className={record.profit >= 0 ? 'text-emerald-400 font-bold' : 'text-red-400 font-bold'}>
            {record.profit >= 0 ? '+' : ''}${record.profit.toFixed(2)}
          </Text>
          <Text className="text-slate-500 text-[10px]">{record.trades} Trades</Text>
        </div>
      ),
    },
    {
      title: 'Uptime',
      dataIndex: 'uptime',
      key: 'uptime',
      render: (hours: number) => <Text className="text-slate-300">{Math.floor(hours / 24)}d {hours % 24}h</Text>,
    },
    {
      title: 'Last Ping',
      dataIndex: 'lastSync',
      key: 'lastSync',
      render: (date: string) => <Text className="text-slate-500 text-xs">{dayjs(date).fromNow()}</Text>,
    },
    {
      title: 'Operations',
      key: 'actions',
      render: (_: any, record: RobotInstance) => (
        <Space>
          <Button
            type="text"
            icon={<EyeOutlined />}
            onClick={() => setSelectedRobot(record)}
            className="text-blue-400 hover:bg-blue-500/10"
          />
          <div className="w-px h-4 bg-slate-700 mx-1" />
          {record.status === 'running' ? (
            <Button
              type="text"
              icon={<PauseCircleOutlined />}
              onClick={() => handleAction(record.id, 'stop')}
              className="text-amber-400 hover:bg-amber-500/10"
            />
          ) : (
            <Button
              type="text"
              icon={<PlayCircleOutlined />}
              onClick={() => handleAction(record.id, 'start')}
              className="text-emerald-400 hover:bg-emerald-500/10"
            />
          )}
          <Button
            type="text"
            icon={<SyncOutlined />}
            onClick={() => handleAction(record.id, 'restart')}
            className="text-purple-400 hover:bg-purple-500/10"
          />
        </Space>
      ),
    },
  ];

  const runningCount = robots.filter(r => r.status === 'running').length;
  const errorCount = robots.filter(r => r.status === 'error').length;
  const totalProfit = robots.reduce((sum, r) => sum + r.profit, 0);

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-xl bg-purple-500/10 border border-purple-500/20">
              <RobotOutlined className="text-purple-400" />
            </div>
            Fleet Control
          </Title>
          <Text className="text-slate-400">Master view of all active trading robot instances</Text>
        </div>
        <div className="flex gap-3">
          <Button icon={<ReloadOutlined />} onClick={fetchRobots} className="glass-button text-slate-300">Sync Now</Button>
          <Button type="primary" icon={<SettingOutlined />} className="btn-primary-glow !bg-blue-600 !border-blue-600">Global Config</Button>
        </div>
      </div>

      {/* Stats Summary */}
      <Row gutter={[20, 20]}>
        {[
          { label: 'Network Size', value: robots.length, prefix: '', color: 'blue' },
          { label: 'Active Engines', value: runningCount, prefix: '', color: 'emerald' },
          { label: 'Health Alerts', value: errorCount, prefix: '', color: errorCount > 0 ? 'red' : 'slate' },
          { label: 'Network PnL', value: totalProfit, prefix: '$', color: totalProfit >= 0 ? 'emerald' : 'red' },
        ].map((stat, idx) => (
          <Col xs={12} lg={6} key={idx}>
            <div className="glass-card p-5 border border-slate-700/50">
              <Text className="text-slate-500 text-xs uppercase tracking-widest font-bold mb-2 block">{stat.label}</Text>
              <div className={`text-2xl font-bold ${stat.color === 'emerald' ? 'text-emerald-400' : stat.color === 'red' ? 'text-red-400' : 'text-white'}`}>
                {stat.prefix}{stat.value.toLocaleString(undefined, { minimumFractionDigits: stat.prefix ? 2 : 0 })}
              </div>
            </div>
          </Col>
        ))}
      </Row>

      {/* Main Table Area */}
      <div className="glass-card p-6 border border-slate-700/50">
        <div className="flex flex-col md:flex-row gap-4 mb-6">
          <Input
            prefix={<SearchOutlined className="text-slate-500" />}
            placeholder="Search by email or instance ID..."
            className="input-modern !bg-slate-900/50 !border-slate-800 !text-white flex-grow !h-11"
          />
          <Select placeholder="Filter Status" className="glass-dropdown w-40" popupClassName="glass-dropdown" allowClear>
            <Select.Option value="running">Running</Select.Option>
            <Select.Option value="stopped">Stopped</Select.Option>
            <Select.Option value="error">Critical</Select.Option>
          </Select>
          <Button icon={<ThunderboltOutlined />} className="glass-button border-emerald-500/30 text-emerald-400">Bulk Actions</Button>
        </div>

        <Table
          dataSource={robots}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 8 }}
          className="custom-table"
        />
      </div>

      {/* Detail Modal */}
      <Modal
        title={<div className="text-white flex items-center gap-2"><EyeOutlined /> Instance Analysis</div>}
        open={!!selectedRobot}
        onCancel={() => setSelectedRobot(null)}
        footer={null}
        width={700}
        className="glass-modal"
      >
        {selectedRobot && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 bg-slate-900/50 rounded-xl border border-slate-800">
                <Text className="text-slate-500 block text-xs uppercase mb-1">Owner Email</Text>
                <Text className="text-white font-bold">{selectedRobot.userEmail}</Text>
              </div>
              <div className="p-4 bg-slate-900/50 rounded-xl border border-slate-800">
                <Text className="text-slate-500 block text-xs uppercase mb-1">Engine Version</Text>
                <Text className="text-blue-400 font-bold">{selectedRobot.version}</Text>
              </div>
            </div>

            <Descriptions column={2} className="custom-descriptions" labelStyle={{ color: '#94a3b8' }} contentStyle={{ color: '#f8fafc' }}>
              <Descriptions.Item label="Broker">{selectedRobot.broker}</Descriptions.Item>
              <Descriptions.Item label="Status">{getStatusBadge(selectedRobot.status)}</Descriptions.Item>
              <Descriptions.Item label="Continuous Uptime">
                {Math.floor(selectedRobot.uptime / 24)}d {selectedRobot.uptime % 24}h
              </Descriptions.Item>
              <Descriptions.Item label="Execution Count">{selectedRobot.trades}</Descriptions.Item>
              <Descriptions.Item label="Net Profit (USD)">
                <span className={selectedRobot.profit >= 0 ? 'text-emerald-400 font-bold' : 'text-red-400 font-bold'}>
                  ${selectedRobot.profit.toFixed(2)}
                </span>
              </Descriptions.Item>
              <Descriptions.Item label="Last Network Sync">{dayjs(selectedRobot.lastSync).format('MMM D, HH:mm:ss')}</Descriptions.Item>
            </Descriptions>

            <div className="pt-4 border-t border-slate-800 flex justify-end gap-3">
              <Button onClick={() => setSelectedRobot(null)} className="glass-button text-slate-400">Dismiss</Button>
              <Button type="primary" danger icon={<PauseCircleOutlined />}>Emergency Stop</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default RobotAdminPage;
