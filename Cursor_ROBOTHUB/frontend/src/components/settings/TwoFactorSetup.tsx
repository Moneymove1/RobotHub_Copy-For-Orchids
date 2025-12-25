import React, { useState } from 'react';
import {
  Modal,
  Steps,
  Button,
  Input,
  message,
  Alert,
  Typography,
  Space,
  Card,
  Divider,
  Tag,
} from 'antd';
import {
  QrcodeOutlined,
  SafetyOutlined,
  CheckCircleOutlined,
  CopyOutlined,
  DownloadOutlined,
} from '@ant-design/icons';
import api from '../../services/api';

const { Text, Title } = Typography;

interface TwoFactorSetupProps {
  visible: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

const TwoFactorSetup: React.FC<TwoFactorSetupProps> = ({
  visible,
  onClose,
  onSuccess,
}) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [qrCode, setQrCode] = useState<string>('');
  const [backupCodes, setBackupCodes] = useState<string[]>([]);
  const [verificationCode, setVerificationCode] = useState('');

  const handleSetup = async () => {
    setLoading(true);
    try {
      const response = await api.post('/auth/2fa/setup');
      setQrCode(response.data.qr_code);
      setBackupCodes(response.data.backup_codes);
      setCurrentStep(1);
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to setup 2FA');
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async () => {
    if (verificationCode.length !== 6) {
      message.error('Please enter a 6-digit code');
      return;
    }

    setLoading(true);
    try {
      await api.post('/auth/2fa/enable', {
        verification_code: verificationCode,
      });
      setCurrentStep(3);
      message.success('2FA enabled successfully!');
      onSuccess();
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Invalid code');
    } finally {
      setLoading(false);
    }
  };

  const copyBackupCodes = () => {
    navigator.clipboard.writeText(backupCodes.join('\n'));
    message.success('Backup codes copied to clipboard');
  };

  const downloadBackupCodes = () => {
    const content = `RobotTraderHub 2FA Backup Codes\n${'='.repeat(40)}\n\n${backupCodes.join('\n')}\n\nKeep these codes safe! Each code can only be used once.`;
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'robottraderhub-backup-codes.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleClose = () => {
    setCurrentStep(0);
    setQrCode('');
    setBackupCodes([]);
    setVerificationCode('');
    onClose();
  };

  const steps = [
    {
      title: 'Start',
      icon: <SafetyOutlined />,
    },
    {
      title: 'Scan QR',
      icon: <QrcodeOutlined />,
    },
    {
      title: 'Backup',
      icon: <DownloadOutlined />,
    },
    {
      title: 'Done',
      icon: <CheckCircleOutlined />,
    },
  ];

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return (
          <div className="text-center py-8">
            <SafetyOutlined style={{ fontSize: 64, color: '#1890ff' }} />
            <Title level={4} className="mt-4">
              Secure Your Account with 2FA
            </Title>
            <Text type="secondary" className="block mb-6">
              Two-factor authentication adds an extra layer of security to your
              account. You'll need to enter a code from your authenticator app
              each time you log in.
            </Text>
            <Alert
              type="info"
              message="You'll need an authenticator app"
              description="Download Google Authenticator, Authy, or any TOTP-compatible app on your phone."
              showIcon
              className="mb-6"
            />
            <Button
              type="primary"
              size="large"
              onClick={handleSetup}
              loading={loading}
            >
              Begin Setup
            </Button>
          </div>
        );

      case 1:
        return (
          <div className="text-center py-4">
            <Title level={4}>Scan this QR Code</Title>
            <Text type="secondary" className="block mb-4">
              Open your authenticator app and scan this QR code
            </Text>
            {qrCode && (
              <div className="flex justify-center mb-6">
                <img
                  src={qrCode}
                  alt="2FA QR Code"
                  style={{ width: 200, height: 200 }}
                />
              </div>
            )}
            <Text type="secondary" className="block mb-4">
              Can't scan? Enter this code manually in your app.
            </Text>
            <Button onClick={() => setCurrentStep(2)}>
              I've Scanned the Code
            </Button>
          </div>
        );

      case 2:
        return (
          <div className="py-4">
            <Title level={4} className="text-center">
              Save Your Backup Codes
            </Title>
            <Alert
              type="warning"
              message="Important!"
              description="Save these backup codes in a secure place. You can use them to access your account if you lose your phone."
              showIcon
              className="mb-4"
            />
            <Card className="mb-4">
              <div className="grid grid-cols-2 gap-2">
                {backupCodes.map((code, index) => (
                  <Tag key={index} className="text-center py-1 text-base">
                    {code}
                  </Tag>
                ))}
              </div>
            </Card>
            <Space className="w-full justify-center mb-6">
              <Button icon={<CopyOutlined />} onClick={copyBackupCodes}>
                Copy Codes
              </Button>
              <Button icon={<DownloadOutlined />} onClick={downloadBackupCodes}>
                Download
              </Button>
            </Space>
            <Divider />
            <Title level={5} className="text-center">
              Enter Verification Code
            </Title>
            <Text type="secondary" className="block text-center mb-4">
              Enter the 6-digit code from your authenticator app
            </Text>
            <div className="flex justify-center gap-4">
              <Input
                value={verificationCode}
                onChange={(e) =>
                  setVerificationCode(e.target.value.replace(/\D/g, ''))
                }
                maxLength={6}
                placeholder="000000"
                style={{ width: 150, textAlign: 'center', fontSize: 24 }}
              />
              <Button
                type="primary"
                onClick={handleVerify}
                loading={loading}
                disabled={verificationCode.length !== 6}
              >
                Verify & Enable
              </Button>
            </div>
          </div>
        );

      case 3:
        return (
          <div className="text-center py-8">
            <CheckCircleOutlined
              style={{ fontSize: 64, color: '#52c41a' }}
            />
            <Title level={4} className="mt-4">
              2FA Enabled Successfully!
            </Title>
            <Text type="secondary" className="block mb-6">
              Your account is now protected with two-factor authentication.
              You'll need to enter a code from your authenticator app each time
              you log in.
            </Text>
            <Button type="primary" onClick={handleClose}>
              Done
            </Button>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <Modal
      title="Set Up Two-Factor Authentication"
      open={visible}
      onCancel={handleClose}
      footer={null}
      width={520}
      maskClosable={false}
    >
      <Steps current={currentStep} items={steps} className="mb-6" />
      {renderStepContent()}
    </Modal>
  );
};

export default TwoFactorSetup;

