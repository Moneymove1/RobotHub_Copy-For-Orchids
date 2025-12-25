import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Button, message, Space } from 'antd';
import { SaveOutlined, ReloadOutlined } from '@ant-design/icons';

const { TextArea } = Input;

interface EmailSettingsData {
  smtp_host: string;
  smtp_port: number;
  smtp_user: string;
  smtp_password: string;
  from_email: string;
  from_name: string;
}

const EmailSettings: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      setLoading(true);
      // TODO: Replace with actual API endpoint
      // const response = await apiService.get('/admin/settings/email');
      const mockSettings: EmailSettingsData = {
        smtp_host: 'smtp.sendgrid.net',
        smtp_port: 587,
        smtp_user: '',
        smtp_password: '',
        from_email: 'noreply@robottraderhub.com',
        from_name: 'RobotTraderHub',
      };
      form.setFieldsValue(mockSettings);
    } catch (error) {
      message.error('Failed to load email settings');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (values: EmailSettingsData) => {
    try {
      setSaving(true);
      // TODO: Replace with actual API endpoint
      // await apiService.put('/admin/settings/email', values);
      message.success('Email settings saved successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to save email settings');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card
      title="Email Settings"
      loading={loading}
      extra={
        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadSettings}>
            Reload
          </Button>
        </Space>
      }
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSave}
      >
        <Form.Item
          name="smtp_host"
          label="SMTP Host"
          rules={[{ required: true, message: 'Please enter SMTP host' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item
          name="smtp_port"
          label="SMTP Port"
          rules={[{ required: true, message: 'Please enter SMTP port' }]}
        >
          <Input type="number" />
        </Form.Item>
        <Form.Item
          name="smtp_user"
          label="SMTP Username"
          rules={[{ required: true, message: 'Please enter SMTP username' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item
          name="smtp_password"
          label="SMTP Password"
          rules={[{ required: true, message: 'Please enter SMTP password' }]}
        >
          <Input.Password />
        </Form.Item>
        <Form.Item
          name="from_email"
          label="From Email"
          rules={[
            { required: true, message: 'Please enter from email' },
            { type: 'email', message: 'Please enter a valid email' },
          ]}
        >
          <Input type="email" />
        </Form.Item>
        <Form.Item
          name="from_name"
          label="From Name"
          rules={[{ required: true, message: 'Please enter from name' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item>
          <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={saving}>
            Save Settings
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default EmailSettings;

