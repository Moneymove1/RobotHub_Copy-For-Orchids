/**
 * Login Page
 */
import React, { useState } from 'react';
import { Card, Form, Input, Button, Typography, message, Checkbox } from 'antd';
import { UserOutlined, LockOutlined, RobotOutlined, SafetyCertificateOutlined } from '@ant-design/icons';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

const { Title, Text } = Typography;

interface LoginForm {
  email: string;
  password: string;
  remember: boolean;
}

const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const [isLoading, setIsLoading] = useState(false);
  const [show2FA, setShow2FA] = useState(false);
  const [tempToken, setTempToken] = useState('');
  const [form] = Form.useForm();

  const from = (location.state as any)?.from?.pathname || '/dashboard';

  const handleSubmit = async (values: LoginForm) => {
    try {
      setIsLoading(true);
      const result = await login(values.email, values.password);

      if (result.requires2FA) {
        setTempToken(result.tempToken || '');
        setShow2FA(true);
        return;
      }

      message.success('Welcome back!');
      navigate(from, { replace: true });
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Invalid email or password');
    } finally {
      setIsLoading(false);
    }
  };

  const handle2FASubmit = async (values: { code: string }) => {
    try {
      setIsLoading(true);
      // For 2FA verification, we pass the temp token as a special indicator
      // The backend should recognize this and validate the TOTP
      const result = await login(tempToken, '', values.code);
      if (result.success) {
        message.success('Welcome back!');
        navigate(from, { replace: true });
      }
    } catch (error: any) {
      message.error(error.response?.data?.message || 'Invalid 2FA code');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative flex items-center justify-center p-4 bg-slate-900 overflow-hidden">
      {/* Background Ambience */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] bg-emerald-500/20 rounded-full blur-[120px] animate-pulse-soft" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[500px] h-[500px] bg-blue-500/20 rounded-full blur-[120px] animate-pulse-soft" style={{ animationDelay: '1s' }} />
      </div>

      <div className="w-full max-w-md relative z-10">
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
          {!show2FA ? (
            <>
              <div className="text-center mb-8">
                <Title level={2} className="!text-white !mb-2">
                  Welcome Back
                </Title>
                <Text className="text-slate-400">
                  Enter your credentials to access your dashboard
                </Text>
              </div>

              <Form
                form={form}
                layout="vertical"
                onFinish={handleSubmit}
                initialValues={{ remember: true }}
                className="space-y-4"
              >
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: 'Please enter your email' },
                    { type: 'email', message: 'Invalid email address' },
                  ]}
                  className="!mb-4"
                >
                  <Input
                    prefix={<UserOutlined className="text-slate-400" />}
                    placeholder="Email Address"
                    size="large"
                    className="input-modern !bg-slate-900/50 !border-slate-700 !text-white !h-12 hover:!border-emerald-500/50 focus:!border-emerald-500"
                  />
                </Form.Item>

                <Form.Item
                  name="password"
                  rules={[{ required: true, message: 'Please enter your password' }]}
                  className="!mb-4"
                >
                  <Input.Password
                    prefix={<LockOutlined className="text-slate-400" />}
                    placeholder="Password"
                    size="large"
                    className="input-modern !bg-slate-900/50 !border-slate-700 !text-white !h-12 hover:!border-emerald-500/50 focus:!border-emerald-500"
                  />
                </Form.Item>

                <div className="flex items-center justify-between !mb-6">
                  <Form.Item name="remember" valuePropName="checked" noStyle>
                    <Checkbox className="custom-checkbox">
                      <span className="text-slate-400">Remember me</span>
                    </Checkbox>
                  </Form.Item>
                  <Link to="/forgot-password" className="text-emerald-400 hover:text-emerald-300 text-sm font-medium transition-colors">
                    Forgot password?
                  </Link>
                </div>

                <Form.Item className="!mb-0">
                  <Button
                    type="primary"
                    htmlType="submit"
                    size="large"
                    block
                    loading={isLoading}
                    className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !h-12 !text-lg !font-medium"
                  >
                    Sign In
                  </Button>
                </Form.Item>
              </Form>

              <div className="mt-8 pt-6 border-t border-slate-700/50 text-center">
                <Text className="text-slate-400 text-sm">
                  Don't have an account?{' '}
                  <Link to="/pricing" className="text-emerald-400 hover:text-emerald-300 font-medium transition-colors">
                    Purchase a license
                  </Link>
                </Text>
                <div className="mt-2 text-xs text-slate-500">
                  Credentials are sent to your email after purchase.
                </div>

                <div className="mt-6 pt-6 border-t border-slate-700/50">
                  <Text className="text-slate-500 text-xs block mb-3 uppercase tracking-wider font-semibold">🧪 Quick Access (Dev Mode)</Text>
                  <div className="grid grid-cols-1 gap-2">
                    <Button
                      onClick={() => handleSubmit({ email: 'signals@robottraderhub.com', password: 'demo123', remember: true })}
                      loading={isLoading}
                      className="!bg-blue-900/30 !border-blue-500/30 !text-blue-300 hover:!text-white hover:!border-blue-500/50 hover:!bg-blue-900/50 !h-10"
                    >
                      📊 Client - Signals Only
                    </Button>
                    <Button
                      onClick={() => handleSubmit({ email: 'vip@robottraderhub.com', password: 'demo123', remember: true })}
                      loading={isLoading}
                      className="!bg-emerald-900/30 !border-emerald-500/30 !text-emerald-300 hover:!text-white hover:!border-emerald-500/50 hover:!bg-emerald-900/50 !h-10"
                    >
                      🤖 VIP - Robot + Signals
                    </Button>
                    <Button
                      onClick={() => handleSubmit({ email: 'admin@robottraderhub.com', password: 'admin123', remember: true })}
                      loading={isLoading}
                      className="!bg-orange-900/30 !border-orange-500/30 !text-orange-300 hover:!text-white hover:!border-orange-500/50 hover:!bg-orange-900/50 !h-10"
                    >
                      ⚙️ Admin Dashboard
                    </Button>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="animate-fade-in">
              <div className="text-center mb-8">
                <div className="w-16 h-16 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-emerald-500/20">
                  <SafetyCertificateOutlined className="text-2xl text-emerald-400" />
                </div>
                <Title level={2} className="!text-white !mb-2">
                  Two-Factor Auth
                </Title>
                <Text className="text-slate-400">
                  Enter the verification code from your authenticator app
                </Text>
              </div>

              <Form layout="vertical" onFinish={handle2FASubmit} className="space-y-6">
                <Form.Item
                  name="code"
                  rules={[{ required: true, message: 'Please enter the code' }]}
                  className="text-center"
                >
                  <Input
                    placeholder="000 000"
                    size="large"
                    maxLength={6}
                    className="input-modern !bg-slate-900/50 !border-slate-700 !text-white !h-16 !text-3xl !text-center !tracking-[0.5em] !font-mono hover:!border-emerald-500/50 focus:!border-emerald-500"
                  />
                </Form.Item>

                <Form.Item className="!mb-0">
                  <Button
                    type="primary"
                    htmlType="submit"
                    size="large"
                    block
                    loading={isLoading}
                    className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !h-12 !text-lg !font-medium"
                  >
                    Verify & Login
                  </Button>
                </Form.Item>
              </Form>

              <div className="text-center mt-6">
                <Button
                  type="link"
                  onClick={() => setShow2FA(false)}
                  className="text-slate-400 hover:text-white transition-colors"
                >
                  Back to login
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
