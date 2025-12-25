import React, { useState, useEffect } from 'react';
import { Card, Input, Select, Button, Table, Tag, Space, AutoComplete } from 'antd';
import { SearchOutlined, ReloadOutlined, DownloadOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface LogEntry {
  id: string;
  timestamp: string;
  level: 'DEBUG' | 'INFO' | 'WARNING' | 'ERROR' | 'CRITICAL';
  service: string;
  message: string;
  metadata?: any;
}

const { Option } = Select;

const LogViewer: React.FC = () => {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [levelFilter, setLevelFilter] = useState<string | undefined>();
  const [serviceFilter, setServiceFilter] = useState<string | undefined>();
  const [searchText, setSearchText] = useState('');

  useEffect(() => {
    loadLogs();
    const interval = setInterval(loadLogs, 5000); // Auto-refresh every 5 seconds
    return () => clearInterval(interval);
  }, []);

  const loadLogs = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/monitoring/logs', {
      //   params: { level: levelFilter, service: serviceFilter, search: searchText },
      // });
      const mockLogs: LogEntry[] = [];
      setLogs(mockLogs);
    } catch (error) {
      console.error('Failed to load logs:', error);
    } finally {
      setLoading(false);
    }
  };

  const getLevelColor = (level: string): string => {
    const colorMap: Record<string, string> = {
      DEBUG: 'default',
      INFO: 'blue',
      WARNING: 'orange',
      ERROR: 'red',
      CRITICAL: 'magenta',
    };
    return colorMap[level] || 'default';
  };

  const filteredLogs = logs.filter((log) => {
    const matchesLevel = !levelFilter || log.level === levelFilter;
    const matchesService = !serviceFilter || log.service === serviceFilter;
    const matchesSearch =
      !searchText || log.message.toLowerCase().includes(searchText.toLowerCase());
    return matchesLevel && matchesService && matchesSearch;
  });

  const columns: ColumnsType<LogEntry> = [
    {
      title: 'Timestamp',
      dataIndex: 'timestamp',
      key: 'timestamp',
      width: 180,
      render: (timestamp: string) => new Date(timestamp).toLocaleString(),
    },
    {
      title: 'Level',
      dataIndex: 'level',
      key: 'level',
      width: 100,
      render: (level: string) => (
        <Tag color={getLevelColor(level)}>{level}</Tag>
      ),
    },
    {
      title: 'Service',
      dataIndex: 'service',
      key: 'service',
      width: 150,
    },
    {
      title: 'Message',
      dataIndex: 'message',
      key: 'message',
      ellipsis: true,
    },
  ];

  return (
    <Card
      title="System Logs"
      extra={
        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadLogs}>
            Refresh
          </Button>
          <Button icon={<DownloadOutlined />}>Export</Button>
        </Space>
      }
    >
      <Space style={{ marginBottom: '16px', width: '100%' }} direction="vertical">
        <Space wrap>
          <Input
            placeholder="Search logs..."
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: '300px' }}
            allowClear
          />
          <Select
            placeholder="Filter by level"
            style={{ width: '150px' }}
            allowClear
            value={levelFilter}
            onChange={setLevelFilter}
          >
            <Option value="DEBUG">DEBUG</Option>
            <Option value="INFO">INFO</Option>
            <Option value="WARNING">WARNING</Option>
            <Option value="ERROR">ERROR</Option>
            <Option value="CRITICAL">CRITICAL</Option>
          </Select>
          <Select
            placeholder="Filter by service"
            style={{ width: '200px' }}
            allowClear
            value={serviceFilter}
            onChange={setServiceFilter}
          >
            <Option value="auth-service">Auth Service</Option>
            <Option value="user-service">User Service</Option>
            <Option value="trading-service">Trading Service</Option>
            <Option value="robot-execution-service">Robot Execution</Option>
            <Option value="signal-service">Signal Service</Option>
          </Select>
        </Space>
      </Space>

      <Table
        columns={columns}
        dataSource={filteredLogs}
        loading={loading}
        rowKey="id"
        pagination={{ pageSize: 50 }}
        scroll={{ y: 400 }}
      />
    </Card>
  );
};

export default LogViewer;

