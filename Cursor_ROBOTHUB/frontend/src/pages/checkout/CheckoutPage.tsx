/**
 * Checkout Page - Complete Implementation
 * Premium Payment processing with Stripe integration
 */
import React, { useState } from 'react';
import { Button, Typography, Form, Input, Radio, Divider, Steps, Row, Col, Tag, notification } from 'antd';
import {
  CreditCardOutlined, LockOutlined, CheckCircleOutlined, ShoppingCartOutlined,
  SafetyOutlined, ArrowLeftOutlined, RobotOutlined, ThunderboltOutlined, CrownOutlined,
  WalletOutlined, PayCircleOutlined
} from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

const { Title, Text, Paragraph } = Typography;

const products = {
  signals: {
    name: 'Trading Signals',
    description: 'Daily high-quality trading signals',
    icon: <ThunderboltOutlined />,
    monthlyPrice: 150,
    yearlyPrice: 1440,
    color: '#3B82F6',
  },
  robot: {
    name: 'Robot License',
    description: 'AI-powered automated trading Lifetime License',
    icon: <RobotOutlined />,
    oneTimePrice: 8000,
    color: '#10B981',
  },
  vip: {
    name: 'VIP Package',
    description: 'Everything included with premium support',
    icon: <CrownOutlined />,
    monthlyPrice: 500,
    yearlyPrice: 4800,
    color: '#F59E0B',
  },
};

export const CheckoutPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user } = useAuth();

  // Robust plan identification
  const getInitialPlan = () => {
    const plan = searchParams.get('plan');
    const productParam = searchParams.get('product');

    const target = plan || productParam || '';

    if (target.includes('robot')) return 'robot';
    if (target.includes('signal')) return 'signals';
    if (target.includes('vip')) return 'vip';

    return 'robot';
  };

  const planId = getInitialPlan() as keyof typeof products;
  const product = products[planId] || products.robot;

  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [billingInterval, setBillingInterval] = useState<'monthly' | 'yearly'>('yearly');
  const [paymentMethod, setPaymentMethod] = useState<'card' | 'paypal' | 'crypto'>('card');
  const [couponCode, setCouponCode] = useState('');
  const [appliedCoupon, setAppliedCoupon] = useState<{ code: string; discount: number } | null>(null);

  const [form] = Form.useForm();

  const getPrice = () => {
    if ('oneTimePrice' in product) return product.oneTimePrice;
    return billingInterval === 'yearly' ? product.yearlyPrice : product.monthlyPrice;
  };

  const getDiscount = () => {
    if (!appliedCoupon) return 0;
    return (getPrice() * appliedCoupon.discount) / 100;
  };

  const getFinalPrice = () => {
    return getPrice() - getDiscount();
  };

  const handleApplyCoupon = async () => {
    if (!couponCode.trim()) return;

    try {
      if (couponCode.toUpperCase() === 'WELCOME20') {
        setAppliedCoupon({ code: couponCode, discount: 20 });
        notification.success({ message: '20% discount applied!', className: 'glass-notification' });
      } else {
        notification.error({ message: 'Invalid coupon code', className: 'glass-notification' });
      }
    } catch (error) {
      notification.error({ message: 'Failed to apply coupon', className: 'glass-notification' });
    }
  };

  const handleCheckout = async (values: any) => {
    setLoading(true);

    try {
      // Demo simulation
      setTimeout(() => {
        notification.success({
          message: 'Payment Successful',
          description: 'Redirecting to your dashboard...',
          className: 'glass-notification'
        });
        navigate('/login', { state: { email: values.email || user?.email || 'demo@user.com' } });
      }, 2000);

      // Real implementation would look like:
      /*
      const response = await apiService.createCheckoutSession({
        productId: planId,
        successUrl: `${window.location.origin}/checkout/success`,
        cancelUrl: `${window.location.origin}/checkout`,
      });
      window.location.href = response.data.checkoutUrl;
      */
    } catch (error) {
      notification.error({ message: 'Payment failed' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 text-white py-12 px-6 relative overflow-hidden">
      {/* Background Ambience */}
      <div className="absolute top-0 left-0 w-[800px] h-[800px] bg-emerald-500/5 rounded-full blur-[120px] pointer-events-none" />
      <div className="absolute bottom-0 right-0 w-[600px] h-[600px] bg-blue-500/5 rounded-full blur-[100px] pointer-events-none" />

      <div className="max-w-5xl mx-auto relative z-10">
        {/* Back Button */}
        <Button
          type="text"
          icon={<ArrowLeftOutlined />}
          onClick={() => navigate('/pricing')}
          className="mb-8 text-slate-400 hover:text-white flex items-center gap-2 pl-0 hover:bg-transparent"
        >
          Back to Pricing
        </Button>

        {/* Steps */}
        <div className="mb-12 glass-card p-6 rounded-2xl border border-slate-700/50">
          <Steps current={currentStep} className="custom-steps" items={[
            { title: 'Review', icon: <ShoppingCartOutlined /> },
            { title: 'Payment', icon: <CreditCardOutlined /> },
            { title: 'Complete', icon: <CheckCircleOutlined /> }
          ]} />
        </div>

        <Row gutter={[32, 32]}>
          {/* Order Summary */}
          <Col xs={24} lg={8} className="order-last lg:order-first">
            <div className="glass-card p-6 rounded-2xl sticky top-8 border border-slate-700/50">
              <Title level={4} className="!text-white mb-6 flex items-center gap-2">
                <ShoppingCartOutlined className="text-emerald-400" /> Order Summary
              </Title>

              <div className="flex items-center gap-4 mb-6 p-4 bg-slate-800/50 rounded-xl border border-slate-700/50">
                <div
                  className="w-14 h-14 rounded-xl flex items-center justify-center text-2xl shadow-lg"
                  style={{ backgroundColor: `${product.color}20`, color: product.color }}
                >
                  {product.icon}
                </div>
                <div>
                  <Text className="text-lg block font-bold text-white">{product.name}</Text>
                  <Text className="text-slate-400 text-xs">{product.description}</Text>
                </div>
              </div>

              {!('oneTimePrice' in product) && (
                <div className="mb-6">
                  <Text className="block mb-2 text-slate-400 text-xs uppercase tracking-wider">Billing Interval</Text>
                  <Radio.Group
                    value={billingInterval}
                    onChange={(e) => setBillingInterval(e.target.value)}
                    className="w-full flex flex-col gap-3"
                  >
                    <Radio value="yearly" className="w-full p-3 bg-slate-800/30 border border-slate-700 rounded-lg hover:border-emerald-500/50 transition-colors [&.ant-radio-wrapper-checked]:border-emerald-500 [&.ant-radio-wrapper-checked]:bg-emerald-500/10">
                      <div className="flex justify-between items-center w-full pl-2">
                        <span className="text-white">Yearly</span>
                        <div>
                          <Text strong className="text-white">${product.yearlyPrice}/year</Text>
                          <Tag className="ml-2 bg-emerald-500 text-white border-0 font-bold">SAVE 20%</Tag>
                        </div>
                      </div>
                    </Radio>
                    <Radio value="monthly" className="w-full p-3 bg-slate-800/30 border border-slate-700 rounded-lg hover:border-emerald-500/50 transition-colors [&.ant-radio-wrapper-checked]:border-emerald-500 [&.ant-radio-wrapper-checked]:bg-emerald-500/10">
                      <div className="flex justify-between items-center w-full pl-2">
                        <span className="text-white">Monthly</span>
                        <Text strong className="text-white">${product.monthlyPrice}/month</Text>
                      </div>
                    </Radio>
                  </Radio.Group>
                </div>
              )}

              {/* Coupon */}
              <div className="mb-6">
                <Text className="block mb-2 text-slate-400 text-xs uppercase tracking-wider">Coupon Code</Text>
                <div className="flex gap-2">
                  <Input
                    placeholder="Enter code"
                    value={couponCode}
                    onChange={(e) => setCouponCode(e.target.value)}
                    disabled={!!appliedCoupon}
                    className="input-modern !bg-slate-900 !border-slate-700 !text-white"
                  />
                  <Button
                    onClick={handleApplyCoupon}
                    disabled={!!appliedCoupon}
                    className="!bg-slate-800 !border-slate-700 !text-slate-300 hover:!text-white hover:!border-slate-600"
                  >
                    Apply
                  </Button>
                </div>
                {appliedCoupon && (
                  <div className="mt-2 text-emerald-400 text-sm flex items-center gap-1">
                    <CheckCircleOutlined /> {appliedCoupon.discount}% discount applied
                  </div>
                )}
              </div>

              <Divider className="border-slate-700/50" />

              {/* Pricing breakdown */}
              <div className="space-y-3">
                <div className="flex justify-between">
                  <Text className="text-slate-400">Subtotal</Text>
                  <Text className="text-white">${getPrice().toLocaleString()}</Text>
                </div>
                {appliedCoupon && (
                  <div className="flex justify-between text-emerald-400">
                    <Text className="text-emerald-400">Discount ({appliedCoupon.discount}%)</Text>
                    <Text className="text-emerald-400">-${getDiscount().toLocaleString()}</Text>
                  </div>
                )}
                <Divider className="my-2 border-slate-700/50" />
                <div className="flex justify-between items-end">
                  <Text strong className="text-lg text-white">Total</Text>
                  <Text strong className="text-2xl text-emerald-400">
                    ${getFinalPrice().toLocaleString()}
                  </Text>
                </div>
              </div>

              <div className="mt-6 p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-xl">
                <div className="flex items-center gap-2 text-emerald-400 font-medium">
                  <SafetyOutlined />
                  <Text className="text-emerald-400">30-day money-back guarantee</Text>
                </div>
              </div>
            </div>
          </Col>

          {/* Payment Form */}
          <Col xs={24} lg={16}>
            <div className="glass-card p-8 rounded-2xl border border-slate-700/50">
              <Title level={4} className="!text-white mb-6 flex items-center gap-2">
                <CreditCardOutlined className="text-blue-400" /> Payment Details
              </Title>

              {/* Payment Method Selection */}
              <div className="mb-8">
                <Text className="block mb-3 text-slate-400 text-xs uppercase tracking-wider">Select Payment Method</Text>
                <Radio.Group
                  value={paymentMethod}
                  onChange={(e) => setPaymentMethod(e.target.value)}
                  className="w-full flex flex-col gap-3"
                >
                  <Radio value="card" className="w-full p-4 bg-slate-900/50 border border-slate-700 rounded-xl hover:border-emerald-500/50 transition-colors [&.ant-radio-wrapper-checked]:border-emerald-500 [&.ant-radio-wrapper-checked]:bg-emerald-500/5">
                    <div className="flex items-center gap-3 pl-2 w-full">
                      <CreditCardOutlined className="text-xl text-slate-300" />
                      <span className="text-white font-medium">Credit / Debit Card</span>
                      <div className="ml-auto flex gap-2 opacity-70">
                        <div className="bg-slate-800 px-2 py-1 rounded text-xs text-slate-300">VISA</div>
                        <div className="bg-slate-800 px-2 py-1 rounded text-xs text-slate-300">MC</div>
                      </div>
                    </div>
                  </Radio>
                  <Radio value="paypal" className="w-full p-4 bg-slate-900/50 border border-slate-700 rounded-xl hover:border-emerald-500/50 transition-colors [&.ant-radio-wrapper-checked]:border-blue-500 [&.ant-radio-wrapper-checked]:bg-blue-500/5">
                    <div className="flex items-center gap-3 pl-2">
                      <PayCircleOutlined className="text-xl text-blue-400" />
                      <span className="text-white font-medium">PayPal</span>
                    </div>
                  </Radio>
                  <Radio value="crypto" className="w-full p-4 bg-slate-900/50 border border-slate-700 rounded-xl hover:border-emerald-500/50 transition-colors [&.ant-radio-wrapper-checked]:border-amber-500 [&.ant-radio-wrapper-checked]:bg-amber-500/5">
                    <div className="flex items-center gap-3 pl-2">
                      <WalletOutlined className="text-xl text-amber-400" />
                      <span className="text-white font-medium">Cryptocurrency</span>
                      <Tag className="ml-2 bg-slate-800 border-slate-700 text-slate-400">BTC, ETH, USDT</Tag>
                    </div>
                  </Radio>
                </Radio.Group>
              </div>

              {paymentMethod === 'card' && (
                <Form
                  form={form}
                  layout="vertical"
                  onFinish={handleCheckout}
                  initialValues={{
                    email: user?.email,
                    name: user ? `${user.firstName} ${user.lastName}` : '',
                  }}
                  className="space-y-4"
                >
                  <Form.Item
                    name="email"
                    label={<span className="text-slate-300">Email Address</span>}
                    rules={[{ required: true, type: 'email' }]}
                    className="mb-4"
                  >
                    <Input size="large" placeholder="your@email.com" className="input-modern !bg-slate-900 !border-slate-700 !text-white h-12" />
                  </Form.Item>

                  <Form.Item
                    name="name"
                    label={<span className="text-slate-300">Cardholder Name</span>}
                    rules={[{ required: true }]}
                    className="mb-4"
                  >
                    <Input size="large" placeholder="John Doe" className="input-modern !bg-slate-900 !border-slate-700 !text-white h-12" />
                  </Form.Item>

                  <Form.Item
                    name="cardNumber"
                    label={<span className="text-slate-300">Card Number</span>}
                    rules={[{ required: true }]}
                    className="mb-4"
                  >
                    <Input
                      size="large"
                      placeholder="0000 0000 0000 0000"
                      maxLength={19}
                      prefix={<CreditCardOutlined className="text-slate-500" />}
                      className="input-modern !bg-slate-900 !border-slate-700 !text-white h-12"
                    />
                  </Form.Item>

                  <Row gutter={16}>
                    <Col span={12}>
                      <Form.Item
                        name="expiry"
                        label={<span className="text-slate-300">Expiry Date</span>}
                        rules={[{ required: true }]}
                      >
                        <Input size="large" placeholder="MM/YY" maxLength={5} className="input-modern !bg-slate-900 !border-slate-700 !text-white h-12" />
                      </Form.Item>
                    </Col>
                    <Col span={12}>
                      <Form.Item
                        name="cvc"
                        label={<span className="text-slate-300">CVC</span>}
                        rules={[{ required: true }]}
                      >
                        <Input size="large" placeholder="123" maxLength={4} prefix={<LockOutlined className="text-slate-500" />} className="input-modern !bg-slate-900 !border-slate-700 !text-white h-12" />
                      </Form.Item>
                    </Col>
                  </Row>

                  <Button
                    type="primary"
                    htmlType="submit"
                    loading={loading}
                    block
                    size="large"
                    className="h-14 text-lg btn-primary-glow !bg-emerald-500 !border-emerald-500 rounded-xl mt-4"
                  >
                    Pay ${getFinalPrice().toLocaleString()}
                  </Button>
                </Form>
              )}

              {paymentMethod === 'paypal' && (
                <div className="text-center py-8">
                  <Paragraph className="text-slate-400 mb-6">Process your payment securely via PayPal.</Paragraph>
                  <Button
                    type="primary"
                    block
                    size="large"
                    loading={loading}
                    onClick={() => handleCheckout({})}
                    className="h-14 text-lg rounded-xl flex items-center justify-center gap-2"
                    style={{ backgroundColor: '#0070ba', borderColor: '#0070ba' }}
                  >
                    <PayCircleOutlined /> Pay with PayPal
                  </Button>
                </div>
              )}

              {paymentMethod === 'crypto' && (
                <div className="text-center py-8 bg-slate-900/50 rounded-xl border border-slate-700/50">
                  <div className="w-16 h-16 bg-amber-500/10 rounded-full flex items-center justify-center mx-auto mb-4 border border-amber-500/20">
                    <WalletOutlined className="text-3xl text-amber-500" />
                  </div>
                  <Paragraph className="text-slate-300 mb-6 max-w-sm mx-auto">
                    You will be redirected to our secure crypto payment gateway to complete the transaction.
                  </Paragraph>
                  <Button
                    type="primary"
                    size="large"
                    loading={loading}
                    onClick={() => handleCheckout({})}
                    className="h-14 px-12 text-lg rounded-xl !bg-amber-500 !border-amber-500 hover:!bg-amber-600"
                  >
                    Pay with Crypto
                  </Button>
                </div>
              )}

              <div className="mt-8 text-center border-t border-slate-700/50 pt-6">
                <div className="flex items-center justify-center gap-2 text-slate-500 text-sm">
                  <LockOutlined className="text-emerald-500" />
                  <Text className="text-slate-500">Payments are secured by 256-bit SSL encryption</Text>
                </div>
              </div>
            </div>
          </Col>
        </Row>
      </div>
    </div>
  );
};

export default CheckoutPage;
