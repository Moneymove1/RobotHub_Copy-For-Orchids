import React, { useState, useEffect } from 'react';
import { Card, Form, InputNumber, Switch, Button, message, Space, Alert } from 'antd';
import { SaveOutlined, ReloadOutlined } from '@ant-design/icons';

interface SecuritySettingsData {
  require_2fa_admin: boolean;
  require_2fa_users: boolean;
  rate_limit_enabled: boolean;
  rate_limit_requests: number;
  rate_limit_window: number;
  password_min_length: number;
  password_require_uppercase: boolean;
  password_require_lowercase: boolean;
  password_require_numbers: boolean;
  password_require_special: boolean;
  session_timeout: number;
}

const SecuritySettings: React.FC = () => {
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
      // const response = await apiService.get('/admin/settings/security');
      const mockSettings: SecuritySettingsData = {
        require_2fa_admin: true,
        require_2fa_users: false,
        rate_limit_enabled: true,
        rate_limit_requests: 100,
        rate_limit_window: 60,
        password_min_length: 8,
        password_require_uppercase: true,
        password_require_lowercase: true,
        password_require_numbers: true,
        password_require_special: false,
        session_timeout: 30,
      };
      form.setFieldsValue(mockSettings);
    } catch (error) {
      message.error('Failed to load security settings');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (values: SecuritySettingsData) => {
    try {
      setSaving(true);
      // TODO: Replace with actual API endpoint
      // await apiService.put('/admin/settings/security', values);
      message.success('Security settings saved successfully');
    } catch (error: any) {
      message.error(error.message || 'Failed to save security settings');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card
      title="Security Settings"
      loading={loading}
      extra={
        <Button icon={<ReloadOutlined />} onClick={loadSettings}>
          Reload
        </Button>
      }
    >
      <Alert
        message="Security Configuration"
        description="Configure security settings that affect all users and admin accounts."
        type="warning"
        showIcon
        style={{ marginBottom: '24px' }}
      />

      <Form
        form={form}
        layout="vertical"
        onFinish={handleSave}
      >
        <Form.Item
          name="require_2fa_admin"
          label="Require 2FA for Admin Accounts"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="require_2fa_users"
          label="Require 2FA for User Accounts"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="rate_limit_enabled"
          label="Enable Rate Limiting"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="rate_limit_requests"
          label="Max Requests per Window"
          rules={[{ required: true, message: 'Please enter max requests' }]}
        >
          <InputNumber min={10} max={1000} style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item
          name="rate_limit_window"
          label="Rate Limit Window (seconds)"
          rules={[{ required: true, message: 'Please enter window duration' }]}
        >
          <InputNumber min={10} max={3600} style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item
          name="password_min_length"
          label="Minimum Password Length"
          rules={[{ required: true, message: 'Please enter minimum length' }]}
        >
          <InputNumber min={6} max={32} style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item
          name="password_require_uppercase"
          label="Require Uppercase Letters"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="password_require_lowercase"
          label="Require Lowercase Letters"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="password_require_numbers"
          label="Require Numbers"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="password_require_special"
          label="Require Special Characters"
          valuePropName="checked"
        >
          <Switch />
        </Form.Item>
        <Form.Item
          name="session_timeout"
          label="Session Timeout (minutes)"
          rules={[{ required: true, message: 'Please enter session timeout' }]}
        >
          <InputNumber min={5} max={480} style={{ width: '100%' }} />
        </Form.Item>
        <Form.Item>
          <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={saving}>
            Save Security Settings
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default SecuritySettings;

