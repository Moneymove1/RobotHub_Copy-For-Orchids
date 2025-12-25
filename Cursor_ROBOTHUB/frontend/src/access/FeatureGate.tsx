/**
 * Feature Gate Component
 * Conditionally renders content based on user's subscription/entitlements
 */
import React from 'react';
import { Card, Button, Typography, Space, Tag, Alert, Skeleton } from 'antd';
import {
  LockOutlined,
  ThunderboltOutlined,
  RobotOutlined,
  CrownOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useCapabilities } from '../hooks/useCapabilities';
import {
  FeatureKey,
  hasFeatureAccess,
  getRequiredPlan,
  PLAN_INFO,
  PlanTier,
} from './featureMatrix';

const { Title, Paragraph, Text } = Typography;

// ============================================================================
// TYPES
// ============================================================================

interface FeatureGateProps {
  /** The feature key to check access for */
  feature: FeatureKey;
  /** Content to render when user has access */
  children: React.ReactNode;
  /** Optional fallback to show instead of default locked card */
  fallback?: React.ReactNode;
  /** Custom CTA URL (default: /pricing) */
  ctaHref?: string;
  /** Whether to show a minimal lock indicator instead of full card */
  minimal?: boolean;
}

interface LockedFeatureCardProps {
  /** The feature that is locked */
  feature: FeatureKey;
  /** CTA button URL */
  ctaHref?: string;
  /** Optional custom title */
  title?: string;
  /** Optional custom description */
  description?: string;
}

// ============================================================================
// ICON MAPPING
// ============================================================================

const PlanIcon: React.FC<{ plan: PlanTier; className?: string }> = ({ plan, className }) => {
  switch (plan) {
    case 'signals':
      return <ThunderboltOutlined className={className} />;
    case 'robot':
      return <RobotOutlined className={className} />;
    case 'vip':
      return <CrownOutlined className={className} />;
    default:
      return <LockOutlined className={className} />;
  }
};

// ============================================================================
// LOCKED FEATURE CARD
// ============================================================================

export const LockedFeatureCard: React.FC<LockedFeatureCardProps> = ({
  feature,
  ctaHref = '/pricing',
  title,
  description,
}) => {
  const navigate = useNavigate();
  const requiredPlan = getRequiredPlan(feature);
  const planInfo = PLAN_INFO[requiredPlan];

  const defaultTitles: Partial<Record<FeatureKey, string>> = {
    'robots.view': 'Trading Robots',
    'robots.manage': 'Robot Management',
    'terminal.access': 'MT5 Terminal',
    'copytrading.use': 'Copy Trading',
    'community.post': 'Community Posts',
    'analytics.advanced': 'Advanced Analytics',
    'vip.lounge': 'VIP Lounge',
  };

  const defaultDescriptions: Partial<Record<FeatureKey, string>> = {
    'robots.view': 'Get access to automated trading robots running 24/7 in the cloud.',
    'robots.manage': 'Configure and control your trading robots with advanced settings.',
    'terminal.access': 'Access a full MT5 terminal directly in your browser.',
    'copytrading.use': 'Automatically copy trades from successful traders.',
    'community.post': 'Share your strategies and insights with the community.',
    'analytics.advanced': 'Unlock detailed performance analytics and reports.',
    'vip.lounge': 'Exclusive access to VIP-only features and content.',
  };

  const displayTitle = title || defaultTitles[feature] || 'Premium Feature';
  const displayDescription =
    description ||
    defaultDescriptions[feature] ||
    `This feature requires the ${planInfo.name} plan or higher.`;

  return (
    <Card
      className="locked-feature-card"
      style={{
        maxWidth: 600,
        margin: '40px auto',
        textAlign: 'center',
        border: `1px solid ${planInfo.color}20`,
        background: `linear-gradient(135deg, ${planInfo.color}05 0%, transparent 100%)`,
      }}
    >
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Lock Icon */}
        <div
          style={{
            width: 80,
            height: 80,
            borderRadius: '50%',
            background: `${planInfo.color}15`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            margin: '0 auto',
          }}
        >
          <LockOutlined style={{ fontSize: 32, color: planInfo.color }} />
        </div>

        {/* Title */}
        <Title level={3} style={{ margin: 0 }}>
          {displayTitle}
        </Title>

        {/* Required Plan Tag */}
        <Tag
          color={planInfo.color}
          icon={<PlanIcon plan={requiredPlan} />}
          style={{ fontSize: 14, padding: '4px 12px' }}
        >
          {planInfo.name} Plan Required
        </Tag>

        {/* Description */}
        <Paragraph type="secondary" style={{ fontSize: 16, marginBottom: 0 }}>
          {displayDescription}
        </Paragraph>

        {/* CTA Button */}
        <Button
          type="primary"
          size="large"
          icon={<ArrowRightOutlined />}
          onClick={() => navigate(ctaHref)}
          style={{
            background: planInfo.color,
            borderColor: planInfo.color,
            height: 48,
            fontSize: 16,
            paddingLeft: 32,
            paddingRight: 32,
          }}
        >
          View Plans
        </Button>

        {/* Additional Info */}
        <Text type="secondary" style={{ fontSize: 12 }}>
          Upgrade your subscription to unlock this feature
        </Text>
      </Space>
    </Card>
  );
};

// ============================================================================
// MINIMAL LOCK INDICATOR
// ============================================================================

const MinimalLock: React.FC<{ feature: FeatureKey; ctaHref?: string }> = ({
  feature,
  ctaHref = '/pricing',
}) => {
  const navigate = useNavigate();
  const requiredPlan = getRequiredPlan(feature);
  const planInfo = PLAN_INFO[requiredPlan];

  return (
    <Alert
      type="warning"
      showIcon
      icon={<LockOutlined />}
      message={
        <Space>
          <span>This feature requires</span>
          <Tag color={planInfo.color}>{planInfo.name}</Tag>
          <Button type="link" size="small" onClick={() => navigate(ctaHref)}>
            Upgrade
          </Button>
        </Space>
      }
      style={{ marginBottom: 16 }}
    />
  );
};

// ============================================================================
// FEATURE GATE COMPONENT
// ============================================================================

const FeatureGate: React.FC<FeatureGateProps> = ({
  feature,
  children,
  fallback,
  ctaHref = '/pricing',
  minimal = false,
}) => {
  const { capabilities, isLoading, error } = useCapabilities();

  // Loading state
  if (isLoading) {
    return (
      <div style={{ padding: 24 }}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </div>
    );
  }

  // Error state - fail open (show content) but log error
  if (error) {
    console.error('Failed to load capabilities:', error);
    // In production, you might want to fail closed instead
    return <>{children}</>;
  }

  // Check access
  const scopes = capabilities?.scopes || [];
  const hasAccess = hasFeatureAccess(feature, scopes);

  // Has access - render children
  if (hasAccess) {
    return <>{children}</>;
  }

  // No access - render fallback or locked card
  if (fallback) {
    return <>{fallback}</>;
  }

  if (minimal) {
    return <MinimalLock feature={feature} ctaHref={ctaHref} />;
  }

  return <LockedFeatureCard feature={feature} ctaHref={ctaHref} />;
};

// ============================================================================
// HOOK VERSION
// ============================================================================

/**
 * Hook to check if user has access to a feature
 */
export function useFeatureAccess(feature: FeatureKey): {
  hasAccess: boolean;
  isLoading: boolean;
  requiredPlan: PlanTier;
} {
  const { capabilities, isLoading } = useCapabilities();
  const scopes = capabilities?.scopes || [];

  return {
    hasAccess: hasFeatureAccess(feature, scopes),
    isLoading,
    requiredPlan: getRequiredPlan(feature),
  };
}

// ============================================================================
// EXPORTS
// ============================================================================

export default FeatureGate;
export { FeatureGate };

