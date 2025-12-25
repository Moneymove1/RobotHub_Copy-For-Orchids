/**
 * Locked Card Component
 * Displays locked features with upgrade CTA
 */
import React from 'react';
import { Card, Button, Typography, Tag, Space } from 'antd';
import { LockOutlined, CheckCircleOutlined, CrownOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;

interface LockedCardProps {
  title: string;
  description: string;
  productSku: string;
  ctaText?: string;
  features?: string[];
  price?: number;
  billingInterval?: 'monthly' | 'yearly' | 'one-time';
  popular?: boolean;
  onUnlock?: () => void;
  className?: string;
}

const LockedCard: React.FC<LockedCardProps> = ({
  title,
  description,
  productSku,
  ctaText = 'Unlock Now',
  features = [],
  price,
  billingInterval,
  popular = false,
  onUnlock,
  className = '',
}) => {
  const navigate = useNavigate();

  const handleUnlockClick = () => {
    if (onUnlock) {
      onUnlock();
    } else {
      navigate(`/checkout?product=${productSku}`);
    }
  };

  const formatPrice = (p: number, interval?: string) => {
    if (interval === 'one-time') {
      return `$${p.toLocaleString()}`;
    }
    return `$${p}/mo`;
  };

  return (
    <Card
      className={`locked-card relative overflow-hidden ${className}`}
      style={{
        background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(6, 182, 212, 0.1) 100%)',
        border: popular ? '2px solid #10b981' : '1px solid rgba(255,255,255,0.1)',
      }}
      hoverable
    >
      {/* Popular badge */}
      {popular && (
        <div className="absolute top-4 right-4">
          <Tag color="gold" icon={<CrownOutlined />}>
            Popular
          </Tag>
        </div>
      )}

      {/* Lock icon */}
      <div className="text-center mb-6">
        <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-slate-800 mb-4">
          <LockOutlined className="text-2xl text-emerald-400" />
        </div>

        <Title level={3} className="!text-white !mb-2">
          {title}
        </Title>

        <Paragraph className="text-slate-400">
          {description}
        </Paragraph>
      </div>

      {/* Price */}
      {price !== undefined && (
        <div className="text-center mb-6">
          <Text className="text-3xl font-bold text-emerald-400">
            {formatPrice(price, billingInterval)}
          </Text>
          {billingInterval === 'one-time' && (
            <Text className="text-slate-400 ml-2">one-time</Text>
          )}
        </div>
      )}

      {/* Features list */}
      {features.length > 0 && (
        <div className="space-y-2 mb-6">
          {features.map((feature, index) => (
            <div key={index} className="flex items-center gap-2 text-slate-300">
              <CheckCircleOutlined className="text-emerald-400" />
              <span>{feature}</span>
            </div>
          ))}
        </div>
      )}

      {/* CTA Button */}
      <Button
        type="primary"
        size="large"
        block
        onClick={handleUnlockClick}
        className="!bg-emerald-500 !border-emerald-500 hover:!bg-emerald-600"
      >
        {ctaText}
      </Button>
    </Card>
  );
};

export default LockedCard;
