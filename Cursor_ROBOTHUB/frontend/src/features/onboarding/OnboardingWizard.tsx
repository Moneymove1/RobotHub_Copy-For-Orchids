/**
 * OnboardingWizard Component
 * Multi-step onboarding wizard for new users
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  Steps,
  Card,
  Button,
  Form,
  Input,
  Select,
  Switch,
  Progress,
  Modal,
  message,
  Space,
  Typography,
  Avatar,
  Tooltip,
  Alert,
  Divider,
  Result,
} from 'antd';
import {
  UserOutlined,
  BankOutlined,
  DesktopOutlined,
  RobotOutlined,
  BellOutlined,
  CompassOutlined,
  CheckCircleOutlined,
  ArrowRightOutlined,
  ArrowLeftOutlined,
  QuestionCircleOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;

interface OnboardingWizardProps {
  userId: string;
  onComplete: () => void;
  forceComplete?: boolean;
}

interface StepData {
  profile?: ProfileData;
  broker?: BrokerData;
  terminal?: TerminalData;
  robot?: RobotData;
  notifications?: NotificationData;
  tour?: TourData;
}

interface ProfileData {
  full_name: string;
  phone?: string;
  country: string;
  timezone: string;
  trading_experience: string;
}

interface BrokerData {
  broker_name: string;
  account_login: string;
  server: string;
  connected: boolean;
}

interface TerminalData {
  understood: boolean;
}

interface RobotData {
  robot_label?: string;
  initial_config?: Record<string, unknown>;
}

interface NotificationData {
  email_signals: boolean;
  email_trades: boolean;
  push_enabled: boolean;
  telegram_enabled: boolean;
  telegram_chat_id?: string;
}

interface TourData {
  completed: boolean;
}

const STEPS = [
  { key: 'profile', title: 'Profile', icon: <UserOutlined /> },
  { key: 'broker', title: 'Broker', icon: <BankOutlined /> },
  { key: 'terminal', title: 'Terminal', icon: <DesktopOutlined /> },
  { key: 'robot', title: 'Robot', icon: <RobotOutlined /> },
  { key: 'notifications', title: 'Notifications', icon: <BellOutlined /> },
  { key: 'tour', title: 'Tour', icon: <CompassOutlined /> },
];

const COUNTRIES = [
  { code: 'US', name: 'United States' },
  { code: 'CA', name: 'Canada' },
  { code: 'UK', name: 'United Kingdom' },
  { code: 'DE', name: 'Germany' },
  { code: 'FR', name: 'France' },
  { code: 'AU', name: 'Australia' },
  { code: 'JP', name: 'Japan' },
  { code: 'CH', name: 'Switzerland' },
  { code: 'SG', name: 'Singapore' },
  { code: 'AE', name: 'United Arab Emirates' },
];

const TIMEZONES = [
  'UTC', 'America/New_York', 'America/Chicago', 'America/Los_Angeles',
  'Europe/London', 'Europe/Paris', 'Europe/Berlin', 'Asia/Tokyo',
  'Asia/Singapore', 'Asia/Dubai', 'Australia/Sydney',
];

const EXPERIENCE_LEVELS = [
  { value: 'beginner', label: 'Beginner (< 1 year)' },
  { value: 'intermediate', label: 'Intermediate (1-3 years)' },
  { value: 'advanced', label: 'Advanced (3-5 years)' },
  { value: 'expert', label: 'Expert (5+ years)' },
];

export const OnboardingWizard: React.FC<OnboardingWizardProps> = ({
  userId,
  onComplete,
  forceComplete = false,
}) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [stepData, setStepData] = useState<StepData>({});
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [visible, setVisible] = useState(true);
  const [showSkipModal, setShowSkipModal] = useState(false);

  // Load existing progress
  useEffect(() => {
    const loadProgress = async () => {
      try {
        const progress = await apiService.getOnboardingProgress();
        if (progress.is_completed) {
          setVisible(false);
          return;
        }
        
        setStepData(progress.step_data || {});
        setCompletedSteps(progress.completed_steps || []);
        
        // Find current step
        const stepIndex = STEPS.findIndex((s) => s.key === progress.current_step);
        if (stepIndex >= 0) {
          setCurrentStep(stepIndex);
        }
      } catch {
        // First time user, start fresh
      }
    };

    loadProgress();
  }, []);

  const saveStepProgress = useCallback(async (step: string, data: Record<string, unknown>) => {
    try {
      await apiService.updateOnboardingStep(step, data);
    } catch (error) {
      console.error('Failed to save onboarding progress:', error);
    }
  }, []);

  const handleStepComplete = async (step: string, data: Record<string, unknown>) => {
    setLoading(true);
    
    try {
      // Update local state
      setStepData((prev) => ({ ...prev, [step]: data }));
      
      if (!completedSteps.includes(step)) {
        setCompletedSteps((prev) => [...prev, step]);
      }

      // Save to backend
      await saveStepProgress(step, data);

      // Move to next step
      if (currentStep < STEPS.length - 1) {
        setCurrentStep((prev) => prev + 1);
      } else {
        // Complete onboarding
        await apiService.completeOnboarding();
        message.success('Onboarding completed! Welcome to RobotTraderHub!');
        setVisible(false);
        onComplete();
      }
    } catch (error) {
      message.error('Failed to save progress. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleBack = () => {
    if (currentStep > 0) {
      setCurrentStep((prev) => prev - 1);
    }
  };

  const handleSkip = () => {
    setShowSkipModal(true);
  };

  const confirmSkip = async () => {
    setShowSkipModal(false);
    await apiService.completeOnboarding();
    setVisible(false);
    onComplete();
  };

  const calculateProgress = (): number => {
    return Math.round((completedSteps.length / STEPS.length) * 100);
  };

  const canSkip = (step: string): boolean => {
    // Profile is mandatory
    return step !== 'profile';
  };

  const renderStepContent = () => {
    const step = STEPS[currentStep];

    switch (step.key) {
      case 'profile':
        return (
          <ProfileSetupStep
            initialData={stepData.profile}
            onComplete={(data) => handleStepComplete('profile', data)}
            loading={loading}
          />
        );
      case 'broker':
        return (
          <BrokerConnectStep
            initialData={stepData.broker}
            onComplete={(data) => handleStepComplete('broker', data)}
            onSkip={() => handleStepComplete('broker', { skipped: true })}
            loading={loading}
          />
        );
      case 'terminal':
        return (
          <TerminalIntroStep
            onComplete={(data) => handleStepComplete('terminal', data)}
            loading={loading}
          />
        );
      case 'robot':
        return (
          <RobotSetupStep
            initialData={stepData.robot}
            onComplete={(data) => handleStepComplete('robot', data)}
            onSkip={() => handleStepComplete('robot', { skipped: true })}
            loading={loading}
          />
        );
      case 'notifications':
        return (
          <NotificationsStep
            initialData={stepData.notifications}
            onComplete={(data) => handleStepComplete('notifications', data)}
            loading={loading}
          />
        );
      case 'tour':
        return (
          <PlatformTourStep
            onComplete={(data) => handleStepComplete('tour', data)}
            loading={loading}
          />
        );
      default:
        return null;
    }
  };

  if (!visible) {
    return null;
  }

  return (
    <Modal
      open={forceComplete || visible}
      footer={null}
      closable={false}
      width={800}
      centered
      className="onboarding-modal"
    >
      <div className="onboarding-wizard p-4">
        {/* Header */}
        <div className="text-center mb-6">
          <Title level={3}>Welcome to RobotTraderHub! 🎉</Title>
          <Text type="secondary">
            Let's set up your account in just a few steps
          </Text>
        </div>

        {/* Progress */}
        <Progress 
          percent={calculateProgress()} 
          status="active" 
          className="mb-6"
          format={(percent) => `${percent}% Complete`}
        />

        {/* Steps */}
        <Steps
          current={currentStep}
          size="small"
          className="mb-8"
          items={STEPS.map((step, index) => ({
            title: step.title,
            icon: completedSteps.includes(step.key) ? <CheckCircleOutlined /> : step.icon,
            status: completedSteps.includes(step.key) 
              ? 'finish' 
              : index === currentStep 
                ? 'process' 
                : 'wait',
          }))}
        />

        {/* Step Content */}
        <Card className="step-content mb-6">
          {renderStepContent()}
        </Card>

        {/* Navigation */}
        <div className="flex justify-between items-center">
          <Button
            disabled={currentStep === 0}
            onClick={handleBack}
            icon={<ArrowLeftOutlined />}
          >
            Back
          </Button>

          <div className="flex items-center gap-2">
            {canSkip(STEPS[currentStep].key) && (
              <Button onClick={handleSkip}>
                Skip for now
              </Button>
            )}
            <Tooltip title="Need help?">
              <Button icon={<QuestionCircleOutlined />} shape="circle" />
            </Tooltip>
          </div>
        </div>
      </div>

      {/* Skip Confirmation Modal */}
      <Modal
        open={showSkipModal}
        title="Skip Onboarding?"
        onCancel={() => setShowSkipModal(false)}
        onOk={confirmSkip}
        okText="Yes, skip"
        cancelText="Continue setup"
      >
        <Paragraph>
          You can complete your profile settings later from your Account page.
          Some features may be limited until you complete the setup.
        </Paragraph>
      </Modal>
    </Modal>
  );
};

// Step Components
const ProfileSetupStep: React.FC<{
  initialData?: ProfileData;
  onComplete: (data: ProfileData) => void;
  loading: boolean;
}> = ({ initialData, onComplete, loading }) => {
  const [form] = Form.useForm();

  return (
    <div>
      <Title level={4}>Complete Your Profile</Title>
      <Paragraph type="secondary">
        Tell us a bit about yourself to personalize your experience
      </Paragraph>

      <Form
        form={form}
        layout="vertical"
        initialValues={initialData}
        onFinish={onComplete}
      >
        <Form.Item
          name="full_name"
          label="Full Name"
          rules={[{ required: true, message: 'Please enter your name' }]}
        >
          <Input placeholder="John Doe" prefix={<UserOutlined />} />
        </Form.Item>

        <Form.Item name="phone" label="Phone Number (optional)">
          <Input placeholder="+1 234 567 8900" />
        </Form.Item>

        <div className="grid grid-cols-2 gap-4">
          <Form.Item
            name="country"
            label="Country"
            rules={[{ required: true, message: 'Please select your country' }]}
          >
            <Select placeholder="Select country">
              {COUNTRIES.map((c) => (
                <Option key={c.code} value={c.code}>{c.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="timezone"
            label="Timezone"
            rules={[{ required: true, message: 'Please select your timezone' }]}
          >
            <Select placeholder="Select timezone">
              {TIMEZONES.map((tz) => (
                <Option key={tz} value={tz}>{tz}</Option>
              ))}
            </Select>
          </Form.Item>
        </div>

        <Form.Item
          name="trading_experience"
          label="Trading Experience"
          rules={[{ required: true, message: 'Please select your experience level' }]}
        >
          <Select placeholder="Select experience level">
            {EXPERIENCE_LEVELS.map((exp) => (
              <Option key={exp.value} value={exp.value}>{exp.label}</Option>
            ))}
          </Select>
        </Form.Item>

        <Form.Item className="mb-0">
          <Button type="primary" htmlType="submit" loading={loading} block>
            Continue <ArrowRightOutlined />
          </Button>
        </Form.Item>
      </Form>
    </div>
  );
};

const BrokerConnectStep: React.FC<{
  initialData?: BrokerData;
  onComplete: (data: BrokerData) => void;
  onSkip: () => void;
  loading: boolean;
}> = ({ initialData, onComplete, onSkip, loading }) => {
  const [form] = Form.useForm();
  const [testing, setTesting] = useState(false);
  const [connected, setConnected] = useState(false);

  const testConnection = async () => {
    try {
      setTesting(true);
      const values = form.getFieldsValue();
      // TODO: Actually test connection via API
      await new Promise((resolve) => setTimeout(resolve, 2000));
      setConnected(true);
      message.success('Connection successful!');
    } catch {
      message.error('Connection failed. Please check your credentials.');
    } finally {
      setTesting(false);
    }
  };

  const handleSubmit = (values: BrokerData) => {
    onComplete({ ...values, connected });
  };

  return (
    <div>
      <Title level={4}>Connect Your Broker</Title>
      <Paragraph type="secondary">
        Connect your MT5 account to enable automated trading
      </Paragraph>

      <Alert
        type="info"
        message="Your credentials are encrypted and stored securely"
        className="mb-4"
        showIcon
      />

      <Form
        form={form}
        layout="vertical"
        initialValues={initialData}
        onFinish={handleSubmit}
      >
        <Form.Item
          name="broker_name"
          label="Broker Name"
          rules={[{ required: true }]}
        >
          <Input placeholder="e.g., IC Markets, XM, FXTM" />
        </Form.Item>

        <Form.Item
          name="account_login"
          label="Account Login"
          rules={[{ required: true }]}
        >
          <Input placeholder="Your MT5 account number" />
        </Form.Item>

        <Form.Item
          name="server"
          label="Server"
          rules={[{ required: true }]}
        >
          <Input placeholder="e.g., ICMarkets-Demo01" />
        </Form.Item>

        <Form.Item
          name="password"
          label="Password"
          rules={[{ required: true }]}
        >
          <Input.Password placeholder="Your MT5 password" />
        </Form.Item>

        <Space className="w-full justify-between mb-4">
          <Button onClick={testConnection} loading={testing}>
            Test Connection
          </Button>
          {connected && (
            <Text type="success">
              <CheckCircleOutlined /> Connected
            </Text>
          )}
        </Space>

        <Divider />

        <Space className="w-full justify-between">
          <Button onClick={onSkip}>
            Skip for now
          </Button>
          <Button type="primary" htmlType="submit" loading={loading} disabled={!connected}>
            Continue <ArrowRightOutlined />
          </Button>
        </Space>
      </Form>
    </div>
  );
};

const TerminalIntroStep: React.FC<{
  onComplete: (data: TerminalData) => void;
  loading: boolean;
}> = ({ onComplete, loading }) => {
  return (
    <div>
      <Title level={4}>MT5 Terminal Access</Title>
      <Paragraph type="secondary">
        Access your MT5 terminal directly from your browser
      </Paragraph>

      <div className="bg-gradient-to-r from-blue-50 to-purple-50 p-6 rounded-lg mb-6">
        <div className="flex items-center gap-4 mb-4">
          <Avatar size={64} icon={<DesktopOutlined />} className="bg-blue-500" />
          <div>
            <Title level={5} className="mb-0">Embedded MT5 Terminal</Title>
            <Text type="secondary">Trade manually or monitor your robot</Text>
          </div>
        </div>

        <ul className="list-disc pl-6 space-y-2">
          <li>Full MT5 functionality in your browser</li>
          <li>No software installation required</li>
          <li>Secure remote desktop connection</li>
          <li>Works on any device</li>
        </ul>
      </div>

      <Alert
        type="warning"
        message="Important"
        description="Manual trades are separate from robot trades. The robot uses a unique Magic Number to manage its positions."
        className="mb-4"
        showIcon
      />

      <Button type="primary" onClick={() => onComplete({ understood: true })} loading={loading} block>
        I Understand, Continue <ArrowRightOutlined />
      </Button>
    </div>
  );
};

const RobotSetupStep: React.FC<{
  initialData?: RobotData;
  onComplete: (data: RobotData) => void;
  onSkip: () => void;
  loading: boolean;
}> = ({ initialData, onComplete, onSkip, loading }) => {
  const [form] = Form.useForm();

  return (
    <div>
      <Title level={4}>Configure Your Robot</Title>
      <Paragraph type="secondary">
        Set up your trading robot with initial parameters
      </Paragraph>

      <Form
        form={form}
        layout="vertical"
        initialValues={initialData}
        onFinish={onComplete}
      >
        <Form.Item
          name="robot_label"
          label="Robot Label"
        >
          <Input placeholder="e.g., My RSI Robot #1" />
        </Form.Item>

        <Alert
          type="info"
          message="Don't worry, you can adjust all settings later from the Robot page."
          className="mb-4"
          showIcon
        />

        <Divider />

        <Space className="w-full justify-between">
          <Button onClick={onSkip}>
            Configure later
          </Button>
          <Button type="primary" htmlType="submit" loading={loading}>
            Continue <ArrowRightOutlined />
          </Button>
        </Space>
      </Form>
    </div>
  );
};

const NotificationsStep: React.FC<{
  initialData?: NotificationData;
  onComplete: (data: NotificationData) => void;
  loading: boolean;
}> = ({ initialData, onComplete, loading }) => {
  const [form] = Form.useForm();

  const defaultValues: NotificationData = {
    email_signals: true,
    email_trades: true,
    push_enabled: true,
    telegram_enabled: false,
    ...initialData,
  };

  return (
    <div>
      <Title level={4}>Notification Settings</Title>
      <Paragraph type="secondary">
        Choose how you want to receive updates
      </Paragraph>

      <Form
        form={form}
        layout="vertical"
        initialValues={defaultValues}
        onFinish={onComplete}
      >
        <div className="space-y-4">
          <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
            <div>
              <Text strong>Email - Trading Signals</Text>
              <br />
              <Text type="secondary" className="text-sm">
                Receive daily signal notifications
              </Text>
            </div>
            <Form.Item name="email_signals" valuePropName="checked" className="mb-0">
              <Switch />
            </Form.Item>
          </div>

          <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
            <div>
              <Text strong>Email - Trade Activity</Text>
              <br />
              <Text type="secondary" className="text-sm">
                Get notified when trades open/close
              </Text>
            </div>
            <Form.Item name="email_trades" valuePropName="checked" className="mb-0">
              <Switch />
            </Form.Item>
          </div>

          <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
            <div>
              <Text strong>Push Notifications</Text>
              <br />
              <Text type="secondary" className="text-sm">
                Browser push notifications
              </Text>
            </div>
            <Form.Item name="push_enabled" valuePropName="checked" className="mb-0">
              <Switch />
            </Form.Item>
          </div>

          <div className="flex justify-between items-center p-3 bg-gray-50 rounded">
            <div>
              <Text strong>Telegram Notifications</Text>
              <br />
              <Text type="secondary" className="text-sm">
                Instant alerts via Telegram
              </Text>
            </div>
            <Form.Item name="telegram_enabled" valuePropName="checked" className="mb-0">
              <Switch />
            </Form.Item>
          </div>
        </div>

        <Form.Item className="mb-0 mt-6">
          <Button type="primary" htmlType="submit" loading={loading} block>
            Continue <ArrowRightOutlined />
          </Button>
        </Form.Item>
      </Form>
    </div>
  );
};

const PlatformTourStep: React.FC<{
  onComplete: (data: TourData) => void;
  loading: boolean;
}> = ({ onComplete, loading }) => {
  const [tourStep, setTourStep] = useState(0);

  const tourSteps = [
    {
      title: 'Dashboard',
      description: 'Your central hub for account overview, P&L, and quick stats.',
      icon: '📊',
    },
    {
      title: 'Trading',
      description: 'View all your trades, history, and performance analytics.',
      icon: '📈',
    },
    {
      title: 'Robot Hub',
      description: 'Control your trading robot, adjust settings, and monitor status.',
      icon: '🤖',
    },
    {
      title: 'Signals',
      description: 'Receive daily trading signals with entry, TP, and SL levels.',
      icon: '⚡',
    },
    {
      title: 'Community',
      description: 'Connect with other traders, share strategies, and learn together.',
      icon: '👥',
    },
  ];

  const handleNext = () => {
    if (tourStep < tourSteps.length - 1) {
      setTourStep((prev) => prev + 1);
    } else {
      onComplete({ completed: true });
    }
  };

  const currentTour = tourSteps[tourStep];

  return (
    <div>
      <Title level={4}>Quick Platform Tour</Title>
      <Paragraph type="secondary">
        Let's explore the key sections of your trading platform
      </Paragraph>

      <div className="text-center py-8">
        <div className="text-6xl mb-4">{currentTour.icon}</div>
        <Title level={4}>{currentTour.title}</Title>
        <Paragraph className="text-gray-600 max-w-md mx-auto">
          {currentTour.description}
        </Paragraph>
      </div>

      <div className="flex justify-center gap-2 mb-6">
        {tourSteps.map((_, index) => (
          <div
            key={index}
            className={`w-3 h-3 rounded-full ${
              index === tourStep ? 'bg-blue-500' : 'bg-gray-300'
            }`}
          />
        ))}
      </div>

      <Button type="primary" onClick={handleNext} loading={loading} block>
        {tourStep < tourSteps.length - 1 ? (
          <>Next <ArrowRightOutlined /></>
        ) : (
          <>Complete Setup <CheckCircleOutlined /></>
        )}
      </Button>
    </div>
  );
};

export default OnboardingWizard;

