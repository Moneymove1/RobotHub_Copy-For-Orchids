/**
 * Set Password Page
 * For new users setting their initial password after purchase
 */
import React, { useState } from 'react';
import { Form, Input, Button, Card, Typography, notification, Result, Progress } from 'antd';
import { LockOutlined, CheckCircleOutlined, ExclamationCircleOutlined, RobotOutlined } from '@ant-design/icons';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;

interface SetPasswordFormValues {
  password: string;
  confirmPassword: string;
}

// Password strength calculator
const getPasswordStrength = (password: string): { strength: number; label: string; color: string } => {
  let strength = 0;

  if (password.length >= 8) strength += 25;
  if (password.length >= 12) strength += 15;
  if (/[a-z]/.test(password)) strength += 15;
  if (/[A-Z]/.test(password)) strength += 15;
  if (/[0-9]/.test(password)) strength += 15;
  if (/[^a-zA-Z0-9]/.test(password)) strength += 15;

  if (strength < 30) return { strength, label: 'Weak', color: '#ff4d4f' };
  if (strength < 60) return { strength, label: 'Fair', color: '#faad14' };
  if (strength < 80) return { strength, label: 'Good', color: '#52c41a' };
  return { strength: 100, label: 'Strong', color: '#10b981' };
};

export const SetPasswordPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [password, setPassword] = useState('');

  const passwordStrength = getPasswordStrength(password);

  const handleSetPassword = async (values: SetPasswordFormValues) => {
    if (!token) {
      notification.error({
        message: 'Error',
        description: 'Invalid or missing token. Please use the link from your email.',
      });
      return;
    }

    if (values.password !== values.confirmPassword) {
      notification.error({
        message: 'Error',
        description: 'Passwords do not match',
      });
      return;
    }

    setLoading(true);
    try {
      await apiService.post('/auth/set-initial-password', {
        temp_token: token,
        new_password: values.password,
      });
      setSuccess(true);
      notification.success({
        message: 'Password Set',
        description: 'Your password has been set successfully!',
      });
    } catch (error: any) {
      notification.error({
        message: 'Error',
        description: error.response?.data?.detail || 'Failed to set password. The link may be expired.',
      });
    } finally {
      setLoading(false);
    }
  };

  // No token
  if (!token) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
        <Card className="w-full max-w-md bg-slate-800 border-slate-700">
          <Result
            status="error"
            title={<span className="text-white">Invalid Link</span>}
            subTitle={<span className="text-slate-400">This password reset link is invalid or has expired. Please request a new one.</span>}
            extra={[
              <Button
                key="reset"
                type="primary"
                onClick={() => navigate('/forgot-password')}
                className="!bg-emerald-500 !border-emerald-500"
              >
                Request New Link
              </Button>,
              <Button key="login" onClick={() => navigate('/login')}>
                Go to Login
              </Button>,
            ]}
          />
        </Card>
      </div>
    );
  }

  // Success
  if (success) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
        <Card className="w-full max-w-md bg-slate-800 border-slate-700">
          <Result
            status="success"
            title={<span className="text-white">Password Set Successfully!</span>}
            subTitle={<span className="text-slate-400">Your account is now ready. You can log in with your new password.</span>}
            extra={[
              <Button
                key="login"
                type="primary"
                size="large"
                onClick={() => navigate('/login')}
                className="!bg-emerald-500 !border-emerald-500"
              >
                Go to Login
              </Button>,
            ]}
          />
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2">
            <RobotOutlined className="text-4xl text-emerald-400" />
            <span className="text-2xl font-bold text-white">RobotTraderHub</span>
          </Link>
        </div>

        <Card className="bg-slate-800 border-slate-700">
          <div className="text-center mb-6">
            <Title level={2} className="!text-white !mb-2">Create Your Password</Title>
            <Paragraph className="text-slate-400">
              Welcome to RobotTraderHub! Please set a secure password for your account.
            </Paragraph>
          </div>

          <Form
            name="set-password"
            onFinish={handleSetPassword}
            layout="vertical"
            requiredMark={false}
          >
            <Form.Item
              name="password"
              rules={[
                { required: true, message: 'Please enter a password' },
                { min: 8, message: 'Password must be at least 8 characters' },
              ]}
            >
              <Input.Password
                prefix={<LockOutlined className="text-slate-400" />}
                placeholder="New Password"
                size="large"
                onChange={(e) => setPassword(e.target.value)}
              />
            </Form.Item>

            {password && (
              <div className="mb-4">
                <div className="flex justify-between mb-1">
                  <Text className="text-slate-400">Password Strength</Text>
                  <Text style={{ color: passwordStrength.color }}>
                    {passwordStrength.label}
                  </Text>
                </div>
                <Progress
                  percent={passwordStrength.strength}
                  strokeColor={passwordStrength.color}
                  showInfo={false}
                  size="small"
                />
                <div className="mt-3 space-y-1">
                  <p className="flex items-center gap-2 text-xs">
                    {password.length >= 8 ? (
                      <CheckCircleOutlined className="text-emerald-500" />
                    ) : (
                      <ExclamationCircleOutlined className="text-slate-500" />
                    )}
                    <span className="text-slate-400">At least 8 characters</span>
                  </p>
                  <p className="flex items-center gap-2 text-xs">
                    {/[A-Z]/.test(password) ? (
                      <CheckCircleOutlined className="text-emerald-500" />
                    ) : (
                      <ExclamationCircleOutlined className="text-slate-500" />
                    )}
                    <span className="text-slate-400">One uppercase letter</span>
                  </p>
                  <p className="flex items-center gap-2 text-xs">
                    {/[0-9]/.test(password) ? (
                      <CheckCircleOutlined className="text-emerald-500" />
                    ) : (
                      <ExclamationCircleOutlined className="text-slate-500" />
                    )}
                    <span className="text-slate-400">One number</span>
                  </p>
                  <p className="flex items-center gap-2 text-xs">
                    {/[^a-zA-Z0-9]/.test(password) ? (
                      <CheckCircleOutlined className="text-emerald-500" />
                    ) : (
                      <ExclamationCircleOutlined className="text-slate-500" />
                    )}
                    <span className="text-slate-400">One special character</span>
                  </p>
                </div>
              </div>
            )}

            <Form.Item
              name="confirmPassword"
              dependencies={['password']}
              rules={[
                { required: true, message: 'Please confirm your password' },
                ({ getFieldValue }) => ({
                  validator(_, value) {
                    if (!value || getFieldValue('password') === value) {
                      return Promise.resolve();
                    }
                    return Promise.reject(new Error('Passwords do not match'));
                  },
                }),
              ]}
            >
              <Input.Password
                prefix={<LockOutlined className="text-slate-400" />}
                placeholder="Confirm Password"
                size="large"
              />
            </Form.Item>

            <Form.Item>
              <Button
                type="primary"
                htmlType="submit"
                size="large"
                block
                loading={loading}
                className="!bg-emerald-500 !border-emerald-500 !h-12"
              >
                Set Password & Continue
              </Button>
            </Form.Item>
          </Form>

          <div className="text-center">
            <Text className="text-slate-500 text-sm">
              Having trouble?{' '}
              <a href="mailto:support@robottraderhub.com" className="text-emerald-400">
                Contact support
              </a>
            </Text>
          </div>
        </Card>
      </div>
    </div>
  );
};

export default SetPasswordPage;
