import React, { useState, useEffect } from 'react';
import { Card, Table, Tag, Button, Modal, Form, Input, message } from 'antd';
import { PlusOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

interface RobotVersion {
  id: string;
  version: string;
  changelog: string;
  released_at: string;
  active_users: number;
  status: 'active' | 'deprecated';
}

const VersionControl: React.FC = () => {
  const [versions, setVersions] = useState<RobotVersion[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    loadVersions();
  }, []);

  const loadVersions = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/robots/versions');
      const mockVersions: RobotVersion[] = [];
      setVersions(mockVersions);
    } catch (error) {
      console.error('Failed to load versions:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateVersion = async (values: any) => {
    try {
      // TODO: Replace with actual API endpoint
      // await apiService.post('/admin/robots/versions', values);
      message.success('Version created successfully');
      setModalVisible(false);
      form.resetFields();
      loadVersions();
    } catch (error: any) {
      message.error(error.message || 'Failed to create version');
    }
  };

  const columns: ColumnsType<RobotVersion> = [
    {
      title: 'Version',
      dataIndex: 'version',
      key: 'version',
      render: (version: string) => <Tag color="blue">{version}</Tag>,
    },
    {
      title: 'Changelog',
      dataIndex: 'changelog',
      key: 'changelog',
      ellipsis: true,
    },
    {
      title: 'Active Users',
      dataIndex: 'active_users',
      key: 'active_users',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'active' ? 'green' : 'default'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Released At',
      dataIndex: 'released_at',
      key: 'released_at',
      render: (date: string) => new Date(date).toLocaleString(),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: '16px', textAlign: 'right' }}>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setModalVisible(true)}
        >
          Create New Version
        </Button>
      </div>

      <Card>
        <Table
          columns={columns}
          dataSource={versions}
          loading={loading}
          rowKey="id"
          pagination={{ pageSize: 20 }}
        />
      </Card>

      <Modal
        title="Create New Robot Version"
        visible={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          form.resetFields();
        }}
        onOk={() => form.submit()}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleCreateVersion}
        >
          <Form.Item
            name="version"
            label="Version Number"
            rules={[{ required: true, message: 'Please enter version number' }]}
          >
            <Input placeholder="e.g., 1.2.0" />
          </Form.Item>
          <Form.Item
            name="changelog"
            label="Changelog"
            rules={[{ required: true, message: 'Please enter changelog' }]}
          >
            <Input.TextArea rows={4} placeholder="Describe the changes in this version" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default VersionControl;

