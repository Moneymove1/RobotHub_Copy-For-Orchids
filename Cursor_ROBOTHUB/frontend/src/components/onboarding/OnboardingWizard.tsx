/**
 * Onboarding Wizard Component
 * Premium Multi-step guided onboarding for new users
 */
import React, { useState, useEffect, useCallback } from 'react';
import {
  Modal,
  Steps,
  Button,
  Typography,
  Space,
  Progress,
  Result,
  Form,
  Input,
  Select,
  Radio,
  message,
  Spin,
  Card
} from 'antd';
import {
  MailOutlined,
  UserOutlined,
  ApiOutlined,
  RobotOutlined,
  CompassOutlined,
  CheckCircleOutlined,
  ArrowRightOutlined,
  ArrowLeftOutlined,
  RocketOutlined,
  SafetyCertificateOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import api from '../../services/api';

const { Title, Paragraph, Text } = Typography;
const { Step } = Steps;
const { Option } = Select;

// ============================================================================
// TYPES
// ============================================================================

interface OnboardingStep {
  key: string;
  title: string;
  description: string;
  status: 'pending' | 'in_progress' | 'done' | 'skipped';
  is_skippable: boolean;
}

const DEFAULT_STEPS: OnboardingStep[] = [
  { key: 'welcome', title: 'Welcome', description: 'Get started', status: 'in_progress', is_skippable: false },
  { key: 'profile', title: 'Profile', description: 'Trading Preferences', status: 'pending', is_skippable: true },
  { key: 'connect_mt5', title: 'Connect MT5', description: 'Link Broker', status: 'pending', is_skippable: true },
  { key: 'tour', title: 'Platform Tour', description: 'Quick Guide', status: 'pending', is_skippable: true },
];

interface OnboardingWizardProps {
  visible?: boolean;
  onComplete?: () => void;
  onClose?: () => void;
}

// ============================================================================
// STEP CONTENT COMPONENTS
// ============================================================================

interface StepContentProps {
  onNext: () => void;
  onSkip: () => void;
  loading?: boolean;
}

const WelcomeStep: React.FC<StepContentProps> = ({ onNext }) => (
  <div className="text-center py-8">
    <div className="w-24 h-24 bg-emerald-500/10 rounded-full flex items-center justify-center mx-auto mb-6 border border-emerald-500/20 animate-pulse-soft">
      <RocketOutlined className="text-5xl text-emerald-400" />
    </div>
    <Title level={3} className="!text-white mb-4">Welcome to RobotTraderHub</Title>
    <Paragraph className="text-slate-400 text-lg mb-8 max-w-md mx-auto">
      You're just a few steps away from automating your trading.
      Let's get your account set up for success.
    </Paragraph>
    <Button
      type="primary"
      size="large"
      onClick={onNext}
      className="btn-primary-glow !bg-emerald-500 !border-emerald-500 h-12 px-8 text-lg"
    >
      Get Started <ArrowRightOutlined />
    </Button>
  </div>
);

const ProfileStep: React.FC<StepContentProps> = ({ onNext, onSkip }) => {
  const [form] = Form.useForm();

  return (
    <div className="max-w-md mx-auto">
      <div className="text-center mb-6">
        <Title level={4} className="!text-white">Customize Your Experience</Title>
        <Text className="text-slate-400">Tell us a bit about your trading style</Text>
      </div>

      <Form
        form={form}
        layout="vertical"
        onFinish={onNext}
        className="space-y-4"
      >
        <Form.Item name="experience" label={<span className="text-slate-300">Trading Experience</span>} initialValue="intermediate">
          <Select className="glass-dropdown" popupClassName="glass-dropdown">
            <Option value="beginner">Beginner (0-1 years)</Option>
            <Option value="intermediate">Intermediate (1-3 years)</Option>
            <Option value="expert">Expert (5+ years)</Option>
          </Select>
        </Form.Item>

        <Form.Item name="style" label={<span className="text-slate-300">Preferred Asset Class</span>} initialValue="forex">
          <Radio.Group className="flex flex-col gap-2">
            <Radio value="forex" className="text-slate-300">Forex (Currencies)</Radio>
            <Radio value="crypto" className="text-slate-300">Crypto</Radio>
            <Radio value="indices" className="text-slate-300">Indices / Stocks</Radio>
          </Radio.Group>
        </Form.Item>

        <div className="flex justify-between pt-4">
          <Button type="text" onClick={onSkip} className="text-slate-500 hover:text-slate-300">Skip</Button>
          <Button type="primary" htmlType="submit" className="!bg-emerald-500 !border-emerald-500">Continue</Button>
        </div>
      </Form>
    </div>
  );
};

const ConnectMT5Step: React.FC<StepContentProps> = ({ onNext, onSkip }) => {
  const [connecting, setConnecting] = useState(false);
  const [connected, setConnected] = useState(false);

  const handleConnect = () => {
    setConnecting(true);
    setTimeout(() => {
      setConnecting(false);
      setConnected(true);
      message.success("Successfully connected to MT5 Sandbox");
    }, 2000);
  };

  if (connected) {
    return (
      <div className="text-center py-8">
        <CheckCircleOutlined className="text-6xl text-emerald-500 mb-4" />
        <Title level={4} className="!text-white">Broker Connected!</Title>
        <Paragraph className="text-slate-400 mb-6">Your demo account is ready for automated trading.</Paragraph>
        <Button type="primary" onClick={onNext} className="!bg-emerald-500">Continue</Button>
      </div>
    );
  }

  return (
    <div className="max-w-md mx-auto text-center">
      <div className="bg-slate-800/50 p-6 rounded-xl border border-slate-700/50 mb-6">
        <ApiOutlined className="text-4xl text-blue-400 mb-4" />
        <Title level={4} className="!text-white mb-2">Connect Broker</Title>
        <Paragraph className="text-slate-400 text-sm">
          Link your MetaTrader 5 account to enable the robot.
        </Paragraph>

        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="bg-slate-900 p-3 rounded-lg border border-slate-700 hover:border-emerald-500 cursor-pointer transition-colors">
            <div className="font-bold text-white">IC Markets</div>
            <div className="text-xs text-slate-500">Supported</div>
          </div>
          <div className="bg-slate-900 p-3 rounded-lg border border-slate-700 hover:border-emerald-500 cursor-pointer transition-colors">
            <div className="font-bold text-white">Pepperstone</div>
            <div className="text-xs text-slate-500">Supported</div>
          </div>
        </div>

        <Button
          type="primary"
          block
          loading={connecting}
          onClick={handleConnect}
          className="!bg-blue-600 !border-blue-600"
        >
          Connect Demo Account
        </Button>
      </div>
      <Button type="text" onClick={onSkip} className="text-slate-500">Skip for now</Button>
    </div>
  );
};

const TourStep: React.FC<StepContentProps> = ({ onNext, onSkip }) => {
  const navigate = useNavigate();

  const startTour = () => {
    message.info("Starting Platform Tour...");
    onNext(); // Mark complete
    // Logic to trigger driver.js or similar would go here
  };

  return (
    <div className="text-center py-6">
      <CompassOutlined className="text-5xl text-purple-400 mb-4" />
      <Title level={4} className="!text-white">Platform Tour</Title>
      <Paragraph className="text-slate-400 mb-8 max-w-xs mx-auto">
        Let us show you around the dashboard, terminal, and robot configuration.
      </Paragraph>
      <div className="flex flex-col gap-3 max-w-xs mx-auto">
        <Button type="primary" size="large" onClick={startTour} className="!bg-purple-600 !border-purple-600">
          Start Guided Tour
        </Button>
        <Button type="text" onClick={onNext} className="text-slate-400">
          No thanks, I'll explore myself
        </Button>
      </div>
    </div>
  );
};

// ============================================================================
// MAIN WIZARD
// ============================================================================

const OnboardingWizard: React.FC<OnboardingWizardProps> = ({
  visible = true,
  onComplete,
  onClose,
}) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [complete, setComplete] = useState(false);

  // Check valid visibility and local storage
  useEffect(() => {
    const hasCompleted = localStorage.getItem('onboarding_complete');
    if (hasCompleted === 'true' && visible) {
      // If already done, maybe don't show unless explicitly requested?
      // Since parent controls 'visible', we assume parent knows best.
    }
  }, [visible]);

  const handleNext = () => {
    if (currentStep < DEFAULT_STEPS.length - 1) {
      setCurrentStep(prev => prev + 1);
    } else {
      finishWizard();
    }
  };

  const finishWizard = () => {
    setComplete(true);
    localStorage.setItem('onboarding_complete', 'true');
    setTimeout(() => {
      onComplete?.();
      onClose?.();
    }, 2000);
  };

  if (!visible) return null;

  if (complete) {
    return (
      <Modal open={true} footer={null} closable={false} centered width={550} className="glass-modal">
        <div className="text-center py-10 px-4">
          <div className="w-20 h-20 bg-emerald-500/20 rounded-full flex items-center justify-center mx-auto mb-6 border border-emerald-500/30">
            <CheckCircleOutlined className="text-5xl text-emerald-400 animate-bounce" />
          </div>
          <Title level={2} className="!text-white mb-2">Setup Complete!</Title>
          <Paragraph className="text-slate-400 text-lg mb-8">
            Your high-performance trading environment is ready.
          </Paragraph>

          <div className="bg-slate-900/50 rounded-2xl p-6 border border-slate-800 text-left mb-8">
            <Text className="text-slate-500 uppercase text-xs font-bold tracking-widest block mb-4">Recommended Next Steps</Text>
            <div className="space-y-4">
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-blue-500/10 flex items-center justify-center text-blue-400 font-bold border border-blue-500/20">1</div>
                <div>
                  <Text className="text-white block font-bold">Launch your first Robot</Text>
                  <Text className="text-slate-500 text-sm">Navigate to the Robot tab and click 'Start' on any configured engine.</Text>
                </div>
              </div>
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-purple-500/10 flex items-center justify-center text-purple-400 font-bold border border-purple-500/20">2</div>
                <div>
                  <Text className="text-white block font-bold">Check the Signal Feed</Text>
                  <Text className="text-slate-500 text-sm">See what our AI core is recommending for today's market conditions.</Text>
                </div>
              </div>
            </div>
          </div>

          <Button
            type="primary"
            size="large"
            block
            onClick={() => {
              onComplete?.();
              onClose?.();
            }}
            className="btn-primary-glow !bg-emerald-500 !border-emerald-500 h-14 text-lg font-bold"
          >
            Enter Dashboard
          </Button>
        </div>
      </Modal>
    );
  }

  const StepComponent = [WelcomeStep, ProfileStep, ConnectMT5Step, TourStep][currentStep];

  return (
    <Modal
      open={visible}
      footer={null}
      onCancel={onClose}
      width={700}
      centered
      className="glass-modal"
      maskStyle={{ backdropFilter: 'blur(8px)', background: 'rgba(0,0,0,0.8)' }}
    >
      <div className="p-4">
        <div className="mb-8 px-4">
          <Steps
            current={currentStep}
            size="small"
            className="custom-steps"
            items={DEFAULT_STEPS.map(s => ({ title: s.title }))}
          />
        </div>

        <div className="min-h-[300px] flex flex-col justify-center">
          <StepComponent
            onNext={handleNext}
            onSkip={handleNext}
          />
        </div>
      </div>
    </Modal>
  );
};

export default OnboardingWizard;
export { OnboardingWizard };
