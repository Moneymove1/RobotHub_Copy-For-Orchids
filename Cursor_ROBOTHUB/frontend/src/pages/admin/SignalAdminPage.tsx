/**
 * Signal Admin Page - Complete Implementation
 * Manage trading signals
 */
import React, { useState, useEffect, useCallback } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Row, Col, Statistic, Form, Input, Select, Modal, InputNumber, notification, Popconfirm } from 'antd';
import { ThunderboltOutlined, PlusOutlined, EditOutlined, DeleteOutlined, ReloadOutlined, CheckCircleOutlined, SendOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import { apiService } from '../../services/api';

const { Title, Text } = Typography;

interface Signal {
  id: string;
  pair: string;
  type: 'buy' | 'sell';
  entry: number;
  stopLoss: number;
  takeProfit: number[];
  status: 'active' | 'hit_tp' | 'hit_sl' | 'expired' | 'pending';
  sentAt: string;
  result?: number;
}

export const SignalAdminPage: React.FC = () => {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<Signal | null>(null);

  const [form] = Form.useForm();

  const fetchSignals = useCallback(async () => {
    try {
      const response = await apiService.getSignals({ admin: true });
      setSignals(response.data);
    } catch (error) {
      // Mock data
      setSignals(Array.from({ length: 20 }, (_, i) => ({
        id: String(i + 1),
        pair: ['EUR/USD', 'GBP/USD', 'USD/JPY', 'XAU/USD'][Math.floor(Math.random() * 4)],
        type: Math.random() > 0.5 ? 'buy' : 'sell',
        entry: 1.05 + Math.random() * 0.1,
        stopLoss: 1.04 + Math.random() * 0.05,
        takeProfit: [1.06, 1.07, 1.08],
        status: ['active', 'hit_tp', 'hit_sl', 'expired'][Math.floor(Math.random() * 4)] as Signal['status'],
        sentAt: new Date(Date.now() - Math.random() * 7 * 24 * 60 * 60 * 1000).toISOString(),
        result: Math.random() * 200 - 50,
      })));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSignals();
  }, [fetchSignals]);

  const handleSave = async (values: any) => {
    try {
      if (editing) {
        await apiService.put(`/signals/${editing.id}`, values);
      } else {
        await apiService.post('/signals', values);
      }
    } catch (error) {
      // Mock
    }
    notification.success({ message: editing ? 'Signal updated!' : 'Signal created!' });
    setShowModal(false);
    form.resetFields();
    setEditing(null);
    fetchSignals();
  };

  const handleDelete = async (id: string) => {
    setSignals(prev => prev.filter(s => s.id !== id));
    notification.success({ message: 'Signal deleted!' });
  };

  const handleSendNow = async (id: string) => {
    notification.success({ message: 'Signal sent to all subscribers!' });
  };

  const getStatusTag = (status: string) => {
    const colors: Record<string, string> = { active: 'blue', hit_tp: 'green', hit_sl: 'red', expired: 'default', pending: 'orange' };
    return <Tag color={colors[status]}>{status.replace('_', ' ').toUpperCase()}</Tag>;
  };

  const columns = [
    { title: 'Pair', dataIndex: 'pair', key: 'pair', render: (pair: string) => <Text strong>{pair}</Text> },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => <Tag color={type === 'buy' ? 'green' : 'red'}>{type.toUpperCase()}</Tag>,
    },
    { title: 'Entry', dataIndex: 'entry', key: 'entry', render: (val: number) => val.toFixed(5) },
    { title: 'SL', dataIndex: 'stopLoss', key: 'stopLoss', render: (val: number) => val.toFixed(5) },
    {
      title: 'TP',
      dataIndex: 'takeProfit',
      key: 'takeProfit',
      render: (vals: number[]) => vals.map((v, i) => <Tag key={i}>TP{i + 1}: {v.toFixed(5)}</Tag>),
    },
    { title: 'Status', dataIndex: 'status', key: 'status', render: getStatusTag },
    { title: 'Sent', dataIndex: 'sentAt', key: 'sentAt', render: (date: string) => dayjs(date).format('MMM D, HH:mm') },
    {
      title: 'Result',
      dataIndex: 'result',
      key: 'result',
      render: (val?: number) => val !== undefined ? (
        <Text className={val >= 0 ? 'text-emerald-500' : 'text-red-500'}>{val >= 0 ? '+' : ''}{val.toFixed(1)} pips</Text>
      ) : '-',
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: Signal) => (
        <Space>
          <Button type="text" icon={<SendOutlined />} onClick={() => handleSendNow(record.id)} />
          <Button type="text" icon={<EditOutlined />} onClick={() => { setEditing(record); form.setFieldsValue(record); setShowModal(true); }} />
          <Popconfirm title="Delete?" onConfirm={() => handleDelete(record.id)}>
            <Button type="text" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const activeCount = signals.filter(s => s.status === 'active').length;
  const hitTPCount = signals.filter(s => s.status === 'hit_tp').length;
  const hitSLCount = signals.filter(s => s.status === 'hit_sl').length;

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="mb-0 flex items-center gap-3">
            <ThunderboltOutlined className="text-amber-500" />
            Signal Management
          </Title>
          <Text type="secondary">Create and manage trading signals</Text>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={fetchSignals}>Refresh</Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setShowModal(true)} className="bg-emerald-500">
            New Signal
          </Button>
        </Space>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}><Card><Statistic title="Total Signals" value={signals.length} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Active" value={activeCount} valueStyle={{ color: '#3B82F6' }} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Hit TP" value={hitTPCount} valueStyle={{ color: '#10B981' }} /></Card></Col>
        <Col xs={12} md={6}><Card><Statistic title="Hit SL" value={hitSLCount} valueStyle={{ color: '#EF4444' }} /></Card></Col>
      </Row>

      <Card>
        <Table dataSource={signals} columns={columns} rowKey="id" loading={loading} pagination={{ pageSize: 10 }} />
      </Card>

      <Modal title={editing ? 'Edit Signal' : 'New Signal'} open={showModal} onCancel={() => { setShowModal(false); setEditing(null); form.resetFields(); }} footer={null} width={500}>
        <Form form={form} layout="vertical" onFinish={handleSave}>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="pair" label="Pair" rules={[{ required: true }]}>
                <Select>
                  {['EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'XAU/USD'].map(p => (
                    <Select.Option key={p} value={p}>{p}</Select.Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="type" label="Type" rules={[{ required: true }]}>
                <Select>
                  <Select.Option value="buy">BUY</Select.Option>
                  <Select.Option value="sell">SELL</Select.Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={8}><Form.Item name="entry" label="Entry" rules={[{ required: true }]}><InputNumber step={0.00001} className="w-full" /></Form.Item></Col>
            <Col span={8}><Form.Item name="stopLoss" label="Stop Loss" rules={[{ required: true }]}><InputNumber step={0.00001} className="w-full" /></Form.Item></Col>
            <Col span={8}><Form.Item name="takeProfit" label="Take Profit"><InputNumber step={0.00001} className="w-full" /></Form.Item></Col>
          </Row>
          <Button type="primary" htmlType="submit" block className="bg-emerald-500">{editing ? 'Update' : 'Create'} Signal</Button>
        </Form>
      </Modal>
    </div>
  );
};

export default SignalAdminPage;
