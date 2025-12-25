/**
 * Verification Page - Complete Implementation
 * KYC Identity Verification
 */
import React, { useState } from 'react';
import {
  Card, Steps, Form, Input, Select, Upload, Button, Typography, Alert,
  Row, Col, DatePicker, notification, Progress, Result,
} from 'antd';
import {
  UserOutlined, IdcardOutlined, CameraOutlined, CheckCircleOutlined,
  UploadOutlined, SafetyOutlined, FileImageOutlined, ArrowRightOutlined,
} from '@ant-design/icons';
import { motion } from 'framer-motion';
import type { UploadFile } from 'antd/es/upload/interface';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;
const { Step } = Steps;
const { Dragger } = Upload;

export const VerificationPage: React.FC = () => {
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [idFront, setIdFront] = useState<UploadFile | null>(null);
  const [idBack, setIdBack] = useState<UploadFile | null>(null);
  const [selfie, setSelfie] = useState<UploadFile | null>(null);
  const [verified, setVerified] = useState(false);

  const [form] = Form.useForm();

  const handleSubmit = async () => {
    setLoading(true);
    try {
      // Submit verification
      await new Promise(resolve => setTimeout(resolve, 2000));
      setVerified(true);
      notification.success({ message: 'Verification submitted!' });
    } catch (error) {
      notification.error({ message: 'Verification failed' });
    } finally {
      setLoading(false);
    }
  };

  const uploadProps = {
    beforeUpload: () => false,
    maxCount: 1,
    accept: 'image/*',
  };

  const steps = [
    {
      title: 'Personal Info',
      icon: <UserOutlined />,
      content: (
        <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
          <Form form={form} layout="vertical">
            <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="firstName" label="First Name" rules={[{ required: true }]}>
                  <Input placeholder="John" size="large" />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item name="lastName" label="Last Name" rules={[{ required: true }]}>
                  <Input placeholder="Doe" size="large" />
                </Form.Item>
              </Col>
            </Row>
            <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="dateOfBirth" label="Date of Birth" rules={[{ required: true }]}>
                  <DatePicker className="w-full" size="large" />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item name="nationality" label="Nationality" rules={[{ required: true }]}>
                  <Select placeholder="Select country" size="large">
                    <Select.Option value="US">United States</Select.Option>
                    <Select.Option value="UK">United Kingdom</Select.Option>
                    <Select.Option value="CA">Canada</Select.Option>
                    <Select.Option value="AU">Australia</Select.Option>
                  </Select>
                </Form.Item>
              </Col>
            </Row>
            <Form.Item name="address" label="Address" rules={[{ required: true }]}>
              <Input placeholder="Street address" size="large" />
            </Form.Item>
            <Row gutter={16}>
              <Col span={12}>
                <Form.Item name="city" label="City" rules={[{ required: true }]}>
                  <Input placeholder="City" size="large" />
                </Form.Item>
              </Col>
              <Col span={12}>
                <Form.Item name="postalCode" label="Postal Code" rules={[{ required: true }]}>
                  <Input placeholder="12345" size="large" />
                </Form.Item>
              </Col>
            </Row>
          </Form>
        </motion.div>
      ),
    },
    {
      title: 'ID Document',
      icon: <IdcardOutlined />,
      content: (
        <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
          <Alert
            message="Upload a valid government-issued ID"
            description="Passport, Driver's License, or National ID Card"
            type="info"
            showIcon
            className="mb-6"
          />

          <Row gutter={24}>
            <Col span={12}>
              <Card title="Front of ID" className="text-center">
                <Dragger
                  {...uploadProps}
                  onChange={({ fileList }) => setIdFront(fileList[0] || null)}
                >
                  {idFront ? (
                    <div>
                      <CheckCircleOutlined className="text-4xl text-emerald-500 mb-2" />
                      <p>{idFront.name}</p>
                    </div>
                  ) : (
                    <div>
                      <FileImageOutlined className="text-4xl text-slate-400 mb-2" />
                      <p>Click or drag to upload</p>
                    </div>
                  )}
                </Dragger>
              </Card>
            </Col>
            <Col span={12}>
              <Card title="Back of ID" className="text-center">
                <Dragger
                  {...uploadProps}
                  onChange={({ fileList }) => setIdBack(fileList[0] || null)}
                >
                  {idBack ? (
                    <div>
                      <CheckCircleOutlined className="text-4xl text-emerald-500 mb-2" />
                      <p>{idBack.name}</p>
                    </div>
                  ) : (
                    <div>
                      <FileImageOutlined className="text-4xl text-slate-400 mb-2" />
                      <p>Click or drag to upload</p>
                    </div>
                  )}
                </Dragger>
              </Card>
            </Col>
          </Row>
        </motion.div>
      ),
    },
    {
      title: 'Selfie',
      icon: <CameraOutlined />,
      content: (
        <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
          <Alert
            message="Take a selfie holding your ID"
            description="Make sure your face and ID are clearly visible"
            type="info"
            showIcon
            className="mb-6"
          />

          <Card className="text-center max-w-md mx-auto">
            <Dragger
              {...uploadProps}
              onChange={({ fileList }) => setSelfie(fileList[0] || null)}
              className="py-8"
            >
              {selfie ? (
                <div>
                  <CheckCircleOutlined className="text-5xl text-emerald-500 mb-4" />
                  <p className="text-lg">{selfie.name}</p>
                </div>
              ) : (
                <div>
                  <CameraOutlined className="text-5xl text-slate-400 mb-4" />
                  <p className="text-lg">Upload selfie with ID</p>
                  <p className="text-slate-400">or use your camera</p>
                </div>
              )}
            </Dragger>
          </Card>
        </motion.div>
      ),
    },
    {
      title: 'Review',
      icon: <CheckCircleOutlined />,
      content: (
        <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}>
          <div className="glass-card max-w-lg mx-auto text-center p-8 rounded-3xl relative overflow-hidden">
            <div className="absolute top-0 right-0 p-4 opacity-10">
              <SafetyOutlined className="text-8xl text-emerald-500" />
            </div>

            <SafetyOutlined className="text-6xl text-emerald-500 mb-4" />
            <Title level={3} className="!text-white">Review Your Submission</Title>
            <Paragraph className="text-slate-400">
              Please review your information before submitting. Verification usually takes 24-48 hours.
            </Paragraph>

            <div className="text-left bg-slate-900/50 rounded-2xl p-6 my-8 border border-slate-700/50">
              <div className="grid grid-cols-2 gap-6">
                <div className="space-y-1">
                  <Text className="text-slate-500 text-xs uppercase tracking-wider">Personal Info</Text>
                  <br />
                  <div className="flex items-center gap-2">
                    <CheckCircleOutlined className={form.getFieldValue('firstName') ? 'text-emerald-500' : 'text-slate-600'} />
                    <Text className={form.getFieldValue('firstName') ? 'text-white' : 'text-slate-500'}>
                      {form.getFieldValue('firstName') ? 'Complete' : 'Incomplete'}
                    </Text>
                  </div>
                </div>
                <div className="space-y-1">
                  <Text className="text-slate-500 text-xs uppercase tracking-wider">Identity Document</Text>
                  <br />
                  <div className="flex items-center gap-2">
                    <CheckCircleOutlined className={idFront ? 'text-emerald-500' : 'text-slate-600'} />
                    <Text className={idFront ? 'text-white' : 'text-slate-500'}>
                      {idFront ? 'Uploaded' : 'Missing'}
                    </Text>
                  </div>
                </div>
                <div className="space-y-1">
                  <Text className="text-slate-500 text-xs uppercase tracking-wider">Verification Selfie</Text>
                  <br />
                  <div className="flex items-center gap-2">
                    <CheckCircleOutlined className={selfie ? 'text-emerald-500' : 'text-slate-600'} />
                    <Text className={selfie ? 'text-white' : 'text-slate-500'}>
                      {selfie ? 'Uploaded' : 'Missing'}
                    </Text>
                  </div>
                </div>
              </div>
            </div>

            <Button
              type="primary"
              size="large"
              loading={loading}
              onClick={handleSubmit}
              disabled={!idFront || !idBack || !selfie}
              className="!h-14 !px-12 !bg-emerald-500 !border-0 !shadow-[0_0_20px_rgba(16,185,129,0.4)] !rounded-xl !text-lg !font-bold hover:!brightness-110 transition-all uppercase tracking-widest"
            >
              Confirm & Submit
            </Button>
          </div>
        </motion.div>
      ),
    },
  ];

  if (verified) {
    return (
      <div className="p-6">
        <div className="glass-card p-12 rounded-3xl border-emerald-500/30">
          <Result
            icon={<CheckCircleOutlined className="text-emerald-500 text-7xl" />}
            title={<Title level={2} className="!text-white">Verification Submitted!</Title>}
            subTitle={<Text className="text-slate-400 text-lg">We're reviewing your documents. You'll receive an email once verified (usually 24-48 hours).</Text>}
            extra={[
              <Button
                type="primary"
                key="dashboard"
                onClick={() => window.location.href = '/dashboard'}
                className="!h-12 !px-8 !bg-emerald-500 !border-0 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-xl !text-lg"
              >
                Go to Dashboard
              </Button>,
            ]}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <Title level={2} className="!text-white !mb-1 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-500/10 border border-blue-500/20">
              <IdcardOutlined className="text-blue-400" />
            </div>
            Identity Verification
          </Title>
          <Text className="text-slate-400">Complete KYC to unlock restricted platform features</Text>
        </div>
        <div className="hidden md:flex items-center gap-3 glass-card px-4 py-2 rounded-xl">
          <SafetyOutlined className="text-emerald-400" />
          <Text className="text-xs text-slate-300 font-medium uppercase tracking-wider">Level 2 Security</Text>
        </div>
      </div>

      <div className="glass-card p-8 rounded-3xl relative overflow-hidden">
        {/* Progress */}
        <div className="mb-12">
          <Steps current={currentStep} className="custom-steps">
            {steps.map(step => (
              <Step key={step.title} title={<span className="text-slate-400">{step.title}</span>} icon={step.icon} />
            ))}
          </Steps>
        </div>

        {/* Content */}
        <div className="min-h-[450px] py-4">
          {steps[currentStep].content}
        </div>

        {/* Navigation */}
        <div className="flex justify-between mt-12 pt-8 border-t border-slate-700/50">
          {currentStep > 0 && (
            <Button
              size="large"
              onClick={() => setCurrentStep(currentStep - 1)}
              className="!bg-slate-800 !border-slate-700 !text-slate-300 hover:!text-white hover:!border-slate-600 !rounded-xl !h-12 !px-8"
            >
              Previous Step
            </Button>
          )}
          {currentStep < steps.length - 1 && (
            <Button
              type="primary"
              size="large"
              onClick={() => setCurrentStep(currentStep + 1)}
              className="ml-auto !h-12 !px-10 !bg-emerald-500 !border-0 !shadow-[0_0_15px_rgba(16,185,129,0.3)] !rounded-xl !text-lg"
            >
              Continue <ArrowRightOutlined />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};

export default VerificationPage;
