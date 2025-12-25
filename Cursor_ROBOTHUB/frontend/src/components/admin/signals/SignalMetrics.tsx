import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Table, Tag, Progress } from 'antd';
import {
  BarChartOutlined,
  RiseOutlined,
  FallOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { Signal } from '../../../types';

interface SignalMetricsProps {
  signals: Signal[];
}

interface SignalStats {
  totalSignals: number;
  successRate: number;
  totalBuy: number;
  totalSell: number;
  avgConfidence: number;
}

const SignalMetrics: React.FC<SignalMetricsProps> = ({ signals }) => {
  const [stats, setStats] = useState<SignalStats>({
    totalSignals: 0,
    successRate: 0,
    totalBuy: 0,
    totalSell: 0,
    avgConfidence: 0,
  });

  useEffect(() => {
    calculateStats();
  }, [signals]);

  const calculateStats = () => {
    const total = signals.length;
    const buy = signals.filter((s) => s.signal_type.includes('buy')).length;
    const sell = signals.filter((s) => s.signal_type.includes('sell')).length;
    
    // TODO: Calculate actual success rate from trade outcomes
    const successRate = 0;
    
    const avgConfidence =
      signals.length > 0
        ? signals.reduce((sum, s) => sum + (s.confidence_level || 0), 0) / signals.length
        : 0;

    setStats({
      totalSignals: total,
      successRate,
      totalBuy: buy,
      totalSell: sell,
      avgConfidence,
    });
  };

  const recentSignals = signals.slice(0, 20);

  const columns: ColumnsType<Signal> = [
    {
      title: 'Symbol',
      dataIndex: 'symbol',
      key: 'symbol',
    },
    {
      title: 'Type',
      dataIndex: 'signal_type',
      key: 'signal_type',
      render: (type: string) => {
        const colorMap: Record<string, string> = {
          buy: 'green',
          sell: 'red',
          strong_buy: 'green',
          strong_sell: 'red',
          neutral: 'default',
        };
        return (
          <Tag color={colorMap[type] || 'default'}>
            {type.toUpperCase().replace('_', ' ')}
          </Tag>
        );
      },
    },
    {
      title: 'Entry Price',
      dataIndex: 'entry_price',
      key: 'entry_price',
      render: (price: number | undefined) =>
        price ? `$${price.toFixed(5)}` : 'N/A',
    },
    {
      title: 'Confidence',
      dataIndex: 'confidence_level',
      key: 'confidence_level',
      render: (level: number | undefined) => {
        if (!level) return 'N/A';
        return (
          <Progress
            percent={level}
            size="small"
            status={level >= 70 ? 'success' : level >= 50 ? 'normal' : 'exception'}
          />
        );
      },
    },
    {
      title: 'RSI',
      dataIndex: 'rsi_value',
      key: 'rsi_value',
      render: (rsi: number | undefined) => (rsi ? rsi.toFixed(2) : 'N/A'),
    },
    {
      title: 'Timeframe',
      dataIndex: 'timeframe',
      key: 'timeframe',
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleString(),
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Total Signals"
              value={stats.totalSignals}
              prefix={<BarChartOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Success Rate"
              value={stats.successRate}
              suffix="%"
              prefix={stats.successRate >= 60 ? <CheckCircleOutlined /> : <CloseCircleOutlined />}
              valueStyle={{
                color: stats.successRate >= 60 ? '#3f8600' : '#cf1322',
              }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Buy Signals"
              value={stats.totalBuy}
              prefix={<RiseOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Sell Signals"
              value={stats.totalSell}
              prefix={<FallOutlined />}
              valueStyle={{ color: '#cf1322' }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="Recent Signals">
        <Table
          columns={columns}
          dataSource={recentSignals}
          rowKey="id"
          pagination={{ pageSize: 20 }}
        />
      </Card>
    </div>
  );
};

export default SignalMetrics;

