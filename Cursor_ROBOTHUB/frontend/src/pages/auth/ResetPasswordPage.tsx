/**
 * Reset Password Page - Complete Implementation
 */
import React, { useState } from 'react';
import { Form, Input, Button, Typography, Alert, Result, Progress } from 'antd';
import { LockOutlined, RobotOutlined, CheckCircleOutlined } from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { apiService } from '../../services/api';

const { Title, Paragraph, Text } = Typography;

export const ResetPasswordPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [passwordStrength, setPasswordStrength] = useState(0);

  const calculatePasswordStrength = (password: string): number => {
    let strength = 0;
    if (password.length >= 8) strength += 25;
    if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength += 25;
    if (/\d/.test(password)) strength += 25;
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) strength += 25;
    return strength;
  };

  const getPasswordStrengthColor = () => {
    if (passwordStrength < 25) return '#EF4444';
    if (passwordStrength < 50) return '#F59E0B';
    if (passwordStrength < 75) return '#3B82F6';
    return '#10B981';
  };

  const handleSubmit = async (values: { password: string; confirmPassword: string }) => {
    if (!token) {
      setError('Invalid or expired reset link');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      await apiService.resetPassword(token, values.password);
      setSuccess(true);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to reset password. The link may have expired.');
    } finally {
      setLoading(false);
    }
  };

  if (!token) {
    return (
      <div className="min-h-screen relative flex items-center justify-center p-4 bg-slate-900 overflow-hidden">
        {/* Background Ambience */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] bg-red-500/10 rounded-full blur-[120px] animate-pulse-soft" />
        </div>

        <div className="glass-card backdrop-blur-xl border border-white/5 shadow-2xl rounded-2xl p-8 max-w-md w-full relative z-10">
          <Result
            status="error"
            title={<span className="text-white text-2xl font-bold">Invalid Reset Link</span>}
            subTitle={<span className="text-slate-400">This password reset link is invalid or has expired.</span>}
            extra={
              <Button
                type="primary"
                onClick={() => navigate('/forgot-password')}
                className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !rounded-xl !h-10"
              >
                Request New Link
              </Button>
            }
          />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen relative flex items-center justify-center p-4 bg-slate-900 overflow-hidden">
      {/* Background Ambience */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] bg-emerald-500/20 rounded-full blur-[120px] animate-pulse-soft" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[500px] h-[500px] bg-blue-500/20 rounded-full blur-[120px] animate-pulse-soft" style={{ animationDelay: '1s' }} />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md relative z-10"
      >
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-3 group">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center shadow-lg shadow-emerald-500/30 group-hover:shadow-emerald-500/50 transition-all duration-300">
              <RobotOutlined className="text-2xl text-white" />
            </div>
            <span className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
              RobotTraderHub
            </span>
          </Link>
        </div>

        <div className="glass-card backdrop-blur-xl border border-white/5 shadow-2xl rounded-2xl p-8">
          {!success ? (
            <>
              <div className="text-center mb-8">
                <Title level={3} className="!text-white !mb-2">Reset your password</Title>
                <Paragraph className="text-slate-400">
                  Please enter your new password below.
                </Paragraph>
              </div>

              {error && (
                <Alert
                  message={error}
                  type="error"
                  showIcon
                  className="mb-6 !bg-red-500/10 !border-red-500/30 text-red-500"
                  closable
                  onClose={() => setError(null)}
                />
              )}

              <Form layout="vertical" onFinish={handleSubmit} className="space-y-4">
                <Form.Item
                  name="password"
                  rules={[
                    { required: true, message: 'Please enter a password' },
                    { min: 8, message: 'Password must be at least 8 characters' },
                  ]}
                  className="!mb-2"
                >
                  <Input.Password
                    prefix={<LockOutlined className="text-slate-400" />}
                    placeholder="New password"
                    size="large"
                    className="input-modern !bg-slate-900/50 !border-slate-700 !text-white !h-12 hover:!border-emerald-500/50 focus:!border-emerald-500"
                    onChange={(e) => setPasswordStrength(calculatePasswordStrength(e.target.value))}
                  />
                </Form.Item>

                <div className="mb-6">
                  <div className="flex justify-between mb-1">
                    <Text className="text-xs text-slate-500">Password strength</Text>
                    <Text className="text-xs font-medium" style={{ color: getPasswordStrengthColor() }}>
                      {passwordStrength < 25 ? 'Weak' : passwordStrength < 50 ? 'Fair' : passwordStrength < 75 ? 'Good' : 'Strong'}
                    </Text>
                  </div>
                  <Progress
                    percent={passwordStrength}
                    showInfo={false}
                    strokeColor={getPasswordStrengthColor()}
                    trailColor="rgba(255,255,255,0.1)"
                    size="small"
                    className="!mb-0"
                  />
                </div>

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
                  className="!mb-6"
                >
                  <Input.Password
                    prefix={<LockOutlined className="text-slate-400" />}
                    placeholder="Confirm new password"
                    size="large"
                    className="input-modern !bg-slate-900/50 !border-slate-700 !text-white !h-12 hover:!border-emerald-500/50 focus:!border-emerald-500"
                  />
                </Form.Item>

                <Button
                  type="primary"
                  htmlType="submit"
                  loading={loading}
                  block
                  size="large"
                  className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !h-12 !text-lg !font-medium"
                >
                  Reset Password
                </Button>
              </Form>
            </>
          ) : (
            <Result
              icon={<div className="w-16 h-16 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto border border-emerald-500/20"><CheckCircleOutlined className="text-3xl text-emerald-500" /></div>}
              title={<span className="text-white text-2xl font-bold">Password Reset Successfully!</span>}
              subTitle={<span className="text-slate-400">Your password has been updated. You can now sign in with your new password.</span>}
              extra={
                <Button
                  type="primary"
                  onClick={() => navigate('/login')}
                  size="large"
                  className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !rounded-xl !h-12 !px-8 !font-medium"
                >
                  Sign In Now
                </Button>
              }
              className="px-0 py-8"
            />
          )}
        </div>
      </motion.div>
    </div>
  );
};

export default ResetPasswordPage;
