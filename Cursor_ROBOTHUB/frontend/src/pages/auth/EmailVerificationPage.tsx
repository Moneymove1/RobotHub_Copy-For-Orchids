/**
 * Email Verification Page
 * 6-digit code verification after registration or password reset
 */
import React, { useState, useRef, useEffect } from 'react';
import { Card, Button, Typography, message, Space, Alert } from 'antd';
import { MailOutlined, ReloadOutlined, CheckCircleFilled } from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;

const EmailVerificationPage: React.FC = () => {
    const navigate = useNavigate();
    const location = useLocation();
    const email = location.state?.email || localStorage.getItem('pending_verification_email') || '';
    const purpose = location.state?.purpose || 'verification';

    const [code, setCode] = useState(['', '', '', '', '', '']);
    const [isLoading, setIsLoading] = useState(false);
    const [isVerified, setIsVerified] = useState(false);
    const [resendCountdown, setResendCountdown] = useState(0);

    const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

    useEffect(() => {
        // Focus first input on mount
        inputRefs.current[0]?.focus();
    }, []);

    useEffect(() => {
        // Countdown timer for resend
        if (resendCountdown > 0) {
            const timer = setTimeout(() => setResendCountdown(resendCountdown - 1), 1000);
            return () => clearTimeout(timer);
        }
    }, [resendCountdown]);

    const handleInputChange = (index: number, value: string) => {
        // Only allow digits
        if (!/^\d*$/.test(value)) return;

        const newCode = [...code];
        newCode[index] = value.slice(-1); // Take only last digit
        setCode(newCode);

        // Auto-focus next input
        if (value && index < 5) {
            inputRefs.current[index + 1]?.focus();
        }

        // Auto-submit when all digits entered
        if (newCode.every(digit => digit) && newCode.join('').length === 6) {
            handleVerify(newCode.join(''));
        }
    };

    const handleKeyDown = (index: number, e: React.KeyboardEvent) => {
        if (e.key === 'Backspace' && !code[index] && index > 0) {
            inputRefs.current[index - 1]?.focus();
        }
    };

    const handlePaste = (e: React.ClipboardEvent) => {
        e.preventDefault();
        const pastedData = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, 6);
        if (pastedData.length === 6) {
            const newCode = pastedData.split('');
            setCode(newCode);
            handleVerify(pastedData);
        }
    };

    const handleVerify = async (verificationCode: string) => {
        setIsLoading(true);
        try {
            const response = await apiService.post('/auth/verify-otp', {
                email,
                code: verificationCode
            });

            if (response.data.verified) {
                setIsVerified(true);
                message.success('Email vérifié avec succès!');

                // Redirect based on purpose
                setTimeout(() => {
                    if (purpose === 'password_reset' && response.data.temp_token) {
                        navigate('/reset-password', { state: { token: response.data.temp_token } });
                    } else {
                        navigate('/onboarding');
                    }
                }, 1500);
            }
        } catch (error: any) {
            message.error(error.response?.data?.detail || 'Code invalide');
            setCode(['', '', '', '', '', '']);
            inputRefs.current[0]?.focus();
        } finally {
            setIsLoading(false);
        }
    };

    const handleResend = async () => {
        if (resendCountdown > 0) return;

        try {
            await apiService.post('/auth/resend-otp', { email, purpose });
            message.success('Code renvoyé à votre email');
            setResendCountdown(60); // 60 seconds cooldown
        } catch (error: any) {
            message.error(error.response?.data?.detail || 'Erreur lors du renvoi');
        }
    };

    if (isVerified) {
        return (
            <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4">
                <Card className="w-full max-w-md text-center !bg-slate-800 !border-slate-700">
                    <CheckCircleFilled className="text-6xl text-emerald-500 mb-4" />
                    <Title level={3} className="!text-white">Email Vérifié!</Title>
                    <Text className="text-slate-400">Redirection en cours...</Text>
                </Card>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4">
            <Card className="w-full max-w-md !bg-slate-800 !border-slate-700">
                <div className="text-center mb-6">
                    <div className="w-16 h-16 bg-emerald-500/20 rounded-full flex items-center justify-center mx-auto mb-4">
                        <MailOutlined className="text-3xl text-emerald-500" />
                    </div>
                    <Title level={3} className="!text-white !mb-2">Vérifiez votre email</Title>
                    <Paragraph className="text-slate-400">
                        Nous avons envoyé un code à 6 chiffres à<br />
                        <Text strong className="text-emerald-400">{email}</Text>
                    </Paragraph>
                </div>

                <Alert
                    message="Vérifiez votre boîte de réception, y compris les spams"
                    type="info"
                    showIcon
                    className="mb-6"
                />

                {/* 6-Digit Input */}
                <div className="flex justify-center gap-2 mb-6" onPaste={handlePaste}>
                    {code.map((digit, index) => (
                        <input
                            key={index}
                            ref={(el) => (inputRefs.current[index] = el)}
                            type="text"
                            inputMode="numeric"
                            maxLength={1}
                            value={digit}
                            onChange={(e) => handleInputChange(index, e.target.value)}
                            onKeyDown={(e) => handleKeyDown(index, e)}
                            disabled={isLoading}
                            className="w-12 h-14 text-center text-2xl font-bold bg-slate-700 border-2 border-slate-600 rounded-lg text-white focus:border-emerald-500 focus:outline-none transition-colors disabled:opacity-50"
                        />
                    ))}
                </div>

                <Button
                    type="primary"
                    size="large"
                    block
                    loading={isLoading}
                    disabled={code.some(d => !d)}
                    onClick={() => handleVerify(code.join(''))}
                    className="!bg-emerald-500 !border-emerald-500 hover:!bg-emerald-600 mb-4"
                >
                    Vérifier
                </Button>

                <div className="text-center">
                    <Space>
                        <Text className="text-slate-400">Vous n'avez pas reçu le code?</Text>
                        <Button
                            type="link"
                            icon={<ReloadOutlined />}
                            onClick={handleResend}
                            disabled={resendCountdown > 0}
                            className="!text-emerald-400"
                        >
                            {resendCountdown > 0 ? `Renvoyer (${resendCountdown}s)` : 'Renvoyer'}
                        </Button>
                    </Space>
                </div>
            </Card>
        </div>
    );
};

export default EmailVerificationPage;
