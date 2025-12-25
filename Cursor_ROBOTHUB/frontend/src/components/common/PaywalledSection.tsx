/**
 * PaywalledSection Component
 * Wrapper component that conditionally renders content based on entitlements
 */
import React from 'react';
import { Spin, Result, Button } from 'antd';
import { LockOutlined, CrownOutlined, ThunderboltOutlined, RocketOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useCapabilities } from '../../hooks/useCapabilities';
import { LockedCard } from './LockedCard';

type RequiredCapability = 
  | 'signals' 
  | 'robot' 
  | 'terminal' 
  | 'community' 
  | 'sandbox' 
  | 'admin' 
  | 'vip';

interface PaywalledSectionProps {
  /** Required capability to view this section */
  requires: RequiredCapability | RequiredCapability[];
  /** Content to show when user has access */
  children: React.ReactNode;
  /** Optional fallback when locked (default: LockedCard) */
  fallback?: React.ReactNode;
  /** Whether to show as a card with blur effect or just hide */
  mode?: 'card' | 'hide' | 'redirect';
  /** Custom title for the lock overlay */
  lockTitle?: string;
  /** Custom description for the lock overlay */
  lockDescription?: string;
  /** Custom CTA label */
  ctaLabel?: string;
  /** Custom CTA href */
  ctaHref?: string;
  /** Additional className */
  className?: string;
}

const capabilityToProductType: Record<RequiredCapability, 'signals' | 'robot' | 'vip'> = {
  signals: 'signals',
  robot: 'robot',
  terminal: 'robot',
  community: 'signals',
  sandbox: 'vip',
  admin: 'vip',
  vip: 'vip',
};

const capabilityMessages: Record<RequiredCapability, { title: string; description: string }> = {
  signals: {
    title: 'Signals Subscription Required',
    description: 'Subscribe to our signals service to receive daily trading signals with TP/SL levels.',
  },
  robot: {
    title: 'Robot Access Required',
    description: 'Purchase a trading robot to unlock this feature and start automated trading.',
  },
  terminal: {
    title: 'MT5 Terminal Access Required',
    description: 'Robot or VIP membership required to access the embedded MT5 terminal.',
  },
  community: {
    title: 'Community Access Required',
    description: 'Join our community to connect with other traders and share strategies.',
  },
  sandbox: {
    title: 'Sandbox Access Required',
    description: 'VIP membership required to access the backtesting sandbox environment.',
  },
  admin: {
    title: 'Admin Access Required',
    description: 'You need admin privileges to access this section.',
  },
  vip: {
    title: 'VIP Membership Required',
    description: 'Upgrade to VIP to unlock all premium features and exclusive content.',
  },
};

export const PaywalledSection: React.FC<PaywalledSectionProps> = ({
  requires,
  children,
  fallback,
  mode = 'card',
  lockTitle,
  lockDescription,
  ctaLabel,
  ctaHref,
  className = '',
}) => {
  const navigate = useNavigate();
  const { capabilities, loading, error } = useCapabilities();

  // Loading state
  if (loading) {
    return (
      <div className={`flex items-center justify-center p-8 ${className}`}>
        <Spin size="large" tip="Checking permissions..." />
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <Result
        status="error"
        title="Failed to load permissions"
        subTitle="Please refresh the page or contact support."
        extra={<Button onClick={() => window.location.reload()}>Refresh</Button>}
      />
    );
  }

  // Check if user has required capabilities
  const requiredCaps = Array.isArray(requires) ? requires : [requires];
  
  const hasAccess = requiredCaps.some((cap) => {
    if (!capabilities) return false;
    
    switch (cap) {
      case 'signals':
        return capabilities.canViewSignals;
      case 'robot':
        return capabilities.canUseRobot;
      case 'terminal':
        return capabilities.canUseTerminal;
      case 'community':
        return capabilities.canAccessCommunity;
      case 'sandbox':
        return capabilities.canAccessSandbox;
      case 'admin':
        return capabilities.isAdmin;
      case 'vip':
        return capabilities.isVIP;
      default:
        return false;
    }
  });

  // User has access - render children
  if (hasAccess) {
    return <div className={className}>{children}</div>;
  }

  // User doesn't have access
  const primaryRequirement = requiredCaps[0];
  const productType = capabilityToProductType[primaryRequirement];
  const defaultMessages = capabilityMessages[primaryRequirement];

  // Mode: hide - just don't render anything
  if (mode === 'hide') {
    return null;
  }

  // Mode: redirect - navigate to pricing/upgrade page
  if (mode === 'redirect') {
    navigate(ctaHref || '/pricing');
    return null;
  }

  // Custom fallback
  if (fallback) {
    return <>{fallback}</>;
  }

  // Default: LockedCard
  return (
    <LockedCard
      locked={true}
      title={lockTitle || defaultMessages.title}
      description={lockDescription || defaultMessages.description}
      ctaLabel={ctaLabel || `Get ${productType.charAt(0).toUpperCase() + productType.slice(1)}`}
      ctaHref={ctaHref || `/checkout?product=${productType}`}
      productType={productType}
      className={className}
    >
      {children}
    </LockedCard>
  );
};

/**
 * UpgradePrompt Component
 * A simpler inline upgrade prompt for smaller sections
 */
interface UpgradePromptProps {
  productType: 'signals' | 'robot' | 'vip';
  message?: string;
  className?: string;
}

export const UpgradePrompt: React.FC<UpgradePromptProps> = ({
  productType,
  message,
  className = '',
}) => {
  const navigate = useNavigate();

  const getIcon = () => {
    switch (productType) {
      case 'signals':
        return <ThunderboltOutlined />;
      case 'vip':
        return <CrownOutlined />;
      default:
        return <RocketOutlined />;
    }
  };

  const getDefaultMessage = () => {
    switch (productType) {
      case 'signals':
        return 'Upgrade to Signals to access this feature';
      case 'vip':
        return 'VIP membership required';
      default:
        return 'Purchase a Robot to unlock this';
    }
  };

  return (
    <div className={`flex items-center gap-3 p-4 bg-gray-100 rounded-lg ${className}`}>
      <div className="text-gray-400 text-xl">{getIcon()}</div>
      <span className="text-gray-600 flex-1">{message || getDefaultMessage()}</span>
      <Button
        type="primary"
        size="small"
        icon={<LockOutlined />}
        onClick={() => navigate(`/checkout?product=${productType}`)}
      >
        Upgrade
      </Button>
    </div>
  );
};

export default PaywalledSection;

