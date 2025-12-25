import React, { useState } from 'react';
import {
  Table,
  Input,
  Select,
  DatePicker,
  Button,
  Space,
  Tag,
  Modal,
  Descriptions,
  Row,
  Col,
} from 'antd';
import { SearchOutlined, ReloadOutlined, EyeOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs, { Dayjs } from 'dayjs';

const { Option } = Select;
const { RangePicker } = DatePicker;

interface AuditLog {
  id: string;
  user_id?: string;
  user_email?: string;
  action: string;
  resource_type: string;
  resource_id?: string;
  ip_address?: string;
  user_agent?: string;
  timestamp: string;
  metadata?: any;
}

interface AuditLogTableProps {
  logs: AuditLog[];
  loading: boolean;
  onRefresh: () => void;
}

const AuditLogTable: React.FC<AuditLogTableProps> = ({ logs, loading, onRefresh }) => {
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [searchText, setSearchText] = useState('');
  const [actionFilter, setActionFilter] = useState<string | undefined>();
  const [resourceTypeFilter, setResourceTypeFilter] = useState<string | undefined>();
  const [dateRange, setDateRange] = useState<[Dayjs, Dayjs] | null>(null);

  const getActionColor = (action: string): string => {
    const actionMap: Record<string, string> = {
      create: 'green',
      update: 'blue',
      delete: 'red',
      login: 'cyan',
      logout: 'default',
      'status_change': 'orange',
    };
    return actionMap[action.toLowerCase()] || 'default';
  };

  const filteredLogs = logs.filter((log) => {
    const matchesSearch =
      !searchText ||
      log.user_email?.toLowerCase().includes(searchText.toLowerCase()) ||
      log.action.toLowerCase().includes(searchText.toLowerCase()) ||
      log.resource_type.toLowerCase().includes(searchText.toLowerCase());
    const matchesAction = !actionFilter || log.action === actionFilter;
    const matchesResourceType = !resourceTypeFilter || log.resource_type === resourceTypeFilter;
    const matchesDateRange =
      !dateRange ||
      (dayjs(log.timestamp).isAfter(dateRange[0]) && dayjs(log.timestamp).isBefore(dateRange[1]));

    return matchesSearch && matchesAction && matchesResourceType && matchesDateRange;
  });

  const columns: ColumnsType<AuditLog> = [
    {
      title: 'Timestamp',
      dataIndex: 'timestamp',
      key: 'timestamp',
      sorter: (a, b) =>
        new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime(),
      render: (timestamp: string) => new Date(timestamp).toLocaleString(),
      width: 180,
    },
    {
      title: 'User',
      dataIndex: 'user_email',
      key: 'user_email',
      render: (email: string | undefined) => email || 'System',
    },
    {
      title: 'Action',
      dataIndex: 'action',
      key: 'action',
      render: (action: string) => (
        <Tag color={getActionColor(action)}>{action.toUpperCase()}</Tag>
      ),
    },
    {
      title: 'Resource Type',
      dataIndex: 'resource_type',
      key: 'resource_type',
    },
    {
      title: 'Resource ID',
      dataIndex: 'resource_id',
      key: 'resource_id',
      render: (id: string | undefined) => (id ? id.substring(0, 8) + '...' : 'N/A'),
    },
    {
      title: 'IP Address',
      dataIndex: 'ip_address',
      key: 'ip_address',
      render: (ip: string | undefined) => ip || 'N/A',
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: AuditLog) => (
        <Button
          icon={<EyeOutlined />}
          size="small"
          onClick={() => {
            setSelectedLog(record);
            setModalVisible(true);
          }}
        >
          View
        </Button>
      ),
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]} style={{ marginBottom: '16px' }}>
        <Col xs={24} sm={12} md={6}>
          <Input
            placeholder="Search logs..."
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            allowClear
          />
        </Col>
        <Col xs={24} sm={12} md={4}>
          <Select
            placeholder="Filter by action"
            style={{ width: '100%' }}
            allowClear
            value={actionFilter}
            onChange={setActionFilter}
          >
            <Option value="create">Create</Option>
            <Option value="update">Update</Option>
            <Option value="delete">Delete</Option>
            <Option value="login">Login</Option>
            <Option value="logout">Logout</Option>
            <Option value="status_change">Status Change</Option>
          </Select>
        </Col>
        <Col xs={24} sm={12} md={4}>
          <Select
            placeholder="Filter by resource"
            style={{ width: '100%' }}
            allowClear
            value={resourceTypeFilter}
            onChange={setResourceTypeFilter}
          >
            <Option value="user">User</Option>
            <Option value="robot">Robot</Option>
            <Option value="subscription">Subscription</Option>
            <Option value="trade">Trade</Option>
            <Option value="signal">Signal</Option>
          </Select>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <RangePicker
            style={{ width: '100%' }}
            value={dateRange}
            onChange={(dates) => setDateRange(dates)}
          />
        </Col>
        <Col xs={24} sm={24} md={4} style={{ textAlign: 'right' }}>
          <Button icon={<ReloadOutlined />} onClick={onRefresh}>
            Refresh
          </Button>
        </Col>
      </Row>

      <Table
        columns={columns}
        dataSource={filteredLogs}
        loading={loading}
        rowKey="id"
        pagination={{
          showSizeChanger: true,
          showTotal: (total) => `Total ${total} logs`,
        }}
        scroll={{ x: 'max-content' }}
      />

      <Modal
        title="Audit Log Details"
        visible={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          setSelectedLog(null);
        }}
        footer={null}
        width={700}
      >
        {selectedLog && (
          <Descriptions bordered column={1}>
            <Descriptions.Item label="Timestamp">
              {new Date(selectedLog.timestamp).toLocaleString()}
            </Descriptions.Item>
            <Descriptions.Item label="User">
              {selectedLog.user_email || 'System'}
            </Descriptions.Item>
            <Descriptions.Item label="Action">
              <Tag color={getActionColor(selectedLog.action)}>
                {selectedLog.action.toUpperCase()}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Resource Type">
              {selectedLog.resource_type}
            </Descriptions.Item>
            <Descriptions.Item label="Resource ID">
              {selectedLog.resource_id || 'N/A'}
            </Descriptions.Item>
            <Descriptions.Item label="IP Address">
              {selectedLog.ip_address || 'N/A'}
            </Descriptions.Item>
            <Descriptions.Item label="User Agent">
              {selectedLog.user_agent || 'N/A'}
            </Descriptions.Item>
            {selectedLog.metadata && (
              <Descriptions.Item label="Metadata">
                <pre>{JSON.stringify(selectedLog.metadata, null, 2)}</pre>
              </Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default AuditLogTable;

