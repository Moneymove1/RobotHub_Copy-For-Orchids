/**
 * Forgot Password Page - Complete Implementation
 */
import React, { useState } from 'react';
import { Form, Input, Button, Typography, Alert, Result } from 'antd';
import { MailOutlined, ArrowLeftOutlined, RobotOutlined } from '@ant-design/icons';
import { motion } from 'framer-motion';
import { Link, useNavigate } from 'react-router-dom';
import { apiService } from '../../services/api';

const { Title, Paragraph } = Typography;

export const ForgotPasswordPage: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [email, setEmail] = useState('');

  const handleSubmit = async (values: { email: string }) => {
    setLoading(true);
    setError(null);

    try {
      await apiService.forgotPassword(values.email);
      setEmail(values.email);
      setSubmitted(true);
    } catch (err: any) {
      // Don't reveal if email exists
      setEmail(values.email);
      setSubmitted(true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen relative flex items-center justify-center p-4 bg-slate-900 overflow-hidden">
      {/* Background Ambience */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] bg-emerald-500/20 rounded-full blur-[120px] animate-pulse-soft" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[500px] h-[500px] bg-purple-500/20 rounded-full blur-[120px] animate-pulse-soft" style={{ animationDelay: '1s' }} />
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
          {!submitted ? (
            <>
              <div className="text-center mb-8">
                <Title level={3} className="!text-white !mb-2">Forgot your password?</Title>
                <Paragraph className="text-slate-400">
                  No worries! Enter your email and we'll send you a reset link.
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

              <Form layout="vertical" onFinish={handleSubmit} className="space-y-6">
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: 'Please enter your email' },
                    { type: 'email', message: 'Please enter a valid email' },
                  ]}
                  className="!mb-0"
                >
                  <Input
                    prefix={<MailOutlined className="text-slate-400" />}
                    placeholder="Email address"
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
                  Send Reset Link
                </Button>
              </Form>

              <div className="text-center mt-6">
                <Link to="/login" className="text-slate-400 hover:text-white flex items-center justify-center gap-2 transition-colors group">
                  <ArrowLeftOutlined className="group-hover:-translate-x-1 transition-transform" /> Back to sign in
                </Link>
              </div>
            </>
          ) : (
            <Result
              status="success"
              title={<span className="text-white text-2xl font-bold">Check your email</span>}
              subTitle={
                <span className="text-slate-400 block mt-2">
                  We've sent a password reset link to <strong className="text-white">{email}</strong>.
                  Please check your inbox and follow the instructions.
                </span>
              }
              extra={[
                <div key="actions" className="flex flex-col gap-3 mt-4">
                  <Button
                    type="primary"
                    key="login"
                    onClick={() => navigate('/login')}
                    className="btn-primary-glow !bg-emerald-500 !border-emerald-500 !h-12 !w-full !rounded-xl"
                  >
                    Back to Sign In
                  </Button>
                  <Button
                    key="resend"
                    type="text"
                    onClick={() => setSubmitted(false)}
                    className="!text-slate-400 hover:!text-white"
                  >
                    Try another email
                  </Button>
                </div>
              ]}
              className="px-0 py-8"
            />
          )}
        </div>
      </motion.div>
    </div>
  );
};

export default ForgotPasswordPage;
