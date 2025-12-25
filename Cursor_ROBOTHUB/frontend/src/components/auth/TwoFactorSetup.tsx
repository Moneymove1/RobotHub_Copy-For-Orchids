/**
 * Two-Factor Authentication Setup Component
 * QR code scanning and verification flow
 */
import React, { useState, useEffect } from 'react';
import {
    Card,
    Steps,
    Button,
    Input,
    Alert,
    message,
    Spin,
    Typography,
    Space,
    Divider,
    Modal,
    List,
    Tag
} from 'antd';
import {
    QrcodeOutlined,
    SafetyCertificateOutlined,
    CheckCircleOutlined,
    CopyOutlined,
    LockOutlined,
    MobileOutlined,
    DownloadOutlined,
    ExclamationCircleOutlined
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;
const { Step } = Steps;

interface TwoFactorSetupProps {
    onComplete?: () => void;
    onSkip?: () => void;
    showSkip?: boolean;
}

interface SetupData {
    secret: string;
    qr_code: string;
    backup_codes: string[];
}

const TwoFactorSetup: React.FC<TwoFactorSetupProps> = ({
    onComplete,
    onSkip,
    showSkip = true
}) => {
    const [currentStep, setCurrentStep] = useState(0);
    const [loading, setLoading] = useState(false);
    const [setupData, setSetupData] = useState<SetupData | null>(null);
    const [verificationCode, setVerificationCode] = useState('');
    const [verifying, setVerifying] = useState(false);
    const [showBackupModal, setShowBackupModal] = useState(false);
    const [backupCodesCopied, setBackupCodesCopied] = useState(false);

    // Initialize 2FA setup
    useEffect(() => {
        initSetup();
    }, []);

    const initSetup = async () => {
        try {
            setLoading(true);
            const response = await apiService.get('/2fa/setup');
            setSetupData(response.data);
        } catch (error: any) {
            if (error.response?.status === 400) {
                message.info('2FA is already enabled on your account');
                onComplete?.();
            } else {
                message.error('Failed to initialize 2FA setup');
            }
        } finally {
            setLoading(false);
        }
    };

    const handleVerify = async () => {
        if (verificationCode.length !== 6) {
            message.error('Please enter a 6-digit code');
            return;
        }

        try {
            setVerifying(true);
            const response = await apiService.post('/2fa/verify', {
                code: verificationCode
            });

            if (response.data.success) {
                message.success('2FA enabled successfully!');
                setCurrentStep(2);
                setShowBackupModal(true);
            }
        } catch (error: any) {
            message.error(error.response?.data?.detail || 'Invalid verification code');
        } finally {
            setVerifying(false);
        }
    };

    const copyBackupCodes = () => {
        if (setupData?.backup_codes) {
            const codesText = setupData.backup_codes.join('\n');
            navigator.clipboard.writeText(codesText);
            setBackupCodesCopied(true);
            message.success('Backup codes copied to clipboard');
        }
    };

    const downloadBackupCodes = () => {
        if (setupData?.backup_codes) {
            const codesText = `RobotTraderHub Backup Codes\n${'='.repeat(30)}\n\n${setupData.backup_codes.join('\n')}\n\n⚠️ Keep these codes safe! Each code can only be used once.`;
            const blob = new Blob([codesText], { type: 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'robottraderhub-backup-codes.txt';
            a.click();
            URL.revokeObjectURL(url);
            message.success('Backup codes downloaded');
        }
    };

    const handleFinish = () => {
        setShowBackupModal(false);
        onComplete?.();
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center py-20">
                <Spin size="large" />
            </div>
        );
    }

    return (
        <div className="two-factor-setup max-w-2xl mx-auto">
            <Card className="bg-slate-800/50 border-slate-700 rounded-xl">
                {/* Header */}
                <div className="text-center mb-8">
                    <div className="w-16 h-16 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-emerald-500/20">
                        <SafetyCertificateOutlined className="text-3xl text-emerald-500" />
                    </div>
                    <Title level={3} className="!text-white !mb-2">
                        Enable Two-Factor Authentication
                    </Title>
                    <Text className="text-slate-400">
                        Add an extra layer of security to your trading account
                    </Text>
                </div>

                {/* Steps */}
                <Steps current={currentStep} className="mb-8">
                    <Step title="Setup App" icon={<MobileOutlined />} />
                    <Step title="Verify Code" icon={<QrcodeOutlined />} />
                    <Step title="Complete" icon={<CheckCircleOutlined />} />
                </Steps>

                {/* Step 1: Setup Authenticator App */}
                {currentStep === 0 && setupData && (
                    <div className="step-content">
                        <div className="grid md:grid-cols-2 gap-8">
                            {/* QR Code */}
                            <div className="text-center">
                                <div className="bg-white p-4 rounded-xl inline-block mb-4">
                                    <img
                                        src={`data:image/png;base64,${setupData.qr_code}`}
                                        alt="QR Code"
                                        className="w-48 h-48"
                                    />
                                </div>
                                <Text className="text-slate-400 text-sm block">
                                    Scan this QR code with your authenticator app
                                </Text>
                            </div>

                            {/* Instructions */}
                            <div className="space-y-4">
                                <Alert
                                    message="Recommended Apps"
                                    description={
                                        <ul className="list-disc pl-4 mt-2 space-y-1">
                                            <li>Google Authenticator</li>
                                            <li>Authy</li>
                                            <li>Microsoft Authenticator</li>
                                            <li>1Password</li>
                                        </ul>
                                    }
                                    type="info"
                                    showIcon
                                    className="!bg-blue-500/10 !border-blue-500/20"
                                />

                                <Divider className="!border-slate-700">
                                    <Text className="text-slate-500">Or enter manually</Text>
                                </Divider>

                                <div className="bg-slate-900/50 p-4 rounded-lg">
                                    <Text className="text-slate-400 text-xs block mb-2">
                                        Secret Key:
                                    </Text>
                                    <div className="flex items-center gap-2">
                                        <code className="text-emerald-400 text-sm font-mono flex-1 break-all">
                                            {setupData.secret}
                                        </code>
                                        <Button
                                            type="text"
                                            icon={<CopyOutlined />}
                                            onClick={() => {
                                                navigator.clipboard.writeText(setupData.secret);
                                                message.success('Secret copied');
                                            }}
                                            className="text-slate-400"
                                        />
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="flex justify-between mt-8 pt-6 border-t border-slate-700">
                            {showSkip && (
                                <Button onClick={onSkip} className="text-slate-400">
                                    Configure Later
                                </Button>
                            )}
                            <Button
                                type="primary"
                                onClick={() => setCurrentStep(1)}
                                className="bg-emerald-500 hover:bg-emerald-600 border-0 ml-auto"
                            >
                                I've Scanned the Code
                            </Button>
                        </div>
                    </div>
                )}

                {/* Step 2: Verify Code */}
                {currentStep === 1 && (
                    <div className="step-content text-center">
                        <div className="max-w-sm mx-auto">
                            <div className="w-16 h-16 bg-blue-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-blue-500/20">
                                <LockOutlined className="text-3xl text-blue-400" />
                            </div>

                            <Title level={4} className="!text-white !mb-4">
                                Enter Verification Code
                            </Title>

                            <Paragraph className="text-slate-400 mb-6">
                                Enter the 6-digit code from your authenticator app to verify the setup
                            </Paragraph>

                            <Input
                                size="large"
                                placeholder="000000"
                                value={verificationCode}
                                onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                                maxLength={6}
                                className="text-center text-2xl font-mono tracking-[0.5em] mb-6"
                                style={{ letterSpacing: '0.5em' }}
                                onPressEnter={handleVerify}
                            />

                            <Alert
                                message="Code refreshes every 30 seconds"
                                type="info"
                                showIcon
                                className="!bg-blue-500/10 !border-blue-500/20 mb-6 text-left"
                            />

                            <div className="flex gap-3">
                                <Button
                                    onClick={() => setCurrentStep(0)}
                                    className="flex-1"
                                >
                                    Back
                                </Button>
                                <Button
                                    type="primary"
                                    onClick={handleVerify}
                                    loading={verifying}
                                    disabled={verificationCode.length !== 6}
                                    className="flex-1 bg-emerald-500 hover:bg-emerald-600 border-0"
                                >
                                    Verify & Enable
                                </Button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Step 3: Complete */}
                {currentStep === 2 && (
                    <div className="step-content text-center">
                        <div className="w-20 h-20 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-emerald-500/20">
                            <CheckCircleOutlined className="text-4xl text-emerald-500" />
                        </div>

                        <Title level={3} className="!text-white !mb-2">
                            2FA Enabled Successfully!
                        </Title>

                        <Paragraph className="text-slate-400 mb-6">
                            Your account is now protected with two-factor authentication
                        </Paragraph>

                        <Button
                            type="primary"
                            size="large"
                            onClick={handleFinish}
                            className="bg-emerald-500 hover:bg-emerald-600 border-0"
                        >
                            Continue to Dashboard
                        </Button>
                    </div>
                )}
            </Card>

            {/* Backup Codes Modal */}
            <Modal
                title={
                    <div className="flex items-center gap-2">
                        <ExclamationCircleOutlined className="text-amber-500" />
                        <span>Save Your Backup Codes</span>
                    </div>
                }
                open={showBackupModal}
                onCancel={() => setShowBackupModal(false)}
                footer={[
                    <Button
                        key="copy"
                        icon={<CopyOutlined />}
                        onClick={copyBackupCodes}
                    >
                        {backupCodesCopied ? 'Copied!' : 'Copy All'}
                    </Button>,
                    <Button
                        key="download"
                        icon={<DownloadOutlined />}
                        onClick={downloadBackupCodes}
                    >
                        Download
                    </Button>,
                    <Button
                        key="done"
                        type="primary"
                        onClick={handleFinish}
                        className="bg-emerald-500 hover:bg-emerald-600 border-0"
                    >
                        I've Saved My Codes
                    </Button>
                ]}
                width={500}
            >
                <Alert
                    message="Important: Save these codes securely"
                    description="If you lose access to your authenticator app, you can use these backup codes to sign in. Each code can only be used once."
                    type="warning"
                    showIcon
                    className="mb-6"
                />

                <div className="bg-slate-100 dark:bg-slate-800 p-4 rounded-lg">
                    <div className="grid grid-cols-2 gap-2">
                        {setupData?.backup_codes.map((code, index) => (
                            <div
                                key={index}
                                className="bg-white dark:bg-slate-700 px-3 py-2 rounded font-mono text-sm text-center"
                            >
                                {code}
                            </div>
                        ))}
                    </div>
                </div>
            </Modal>
        </div>
    );
};

export default TwoFactorSetup;

