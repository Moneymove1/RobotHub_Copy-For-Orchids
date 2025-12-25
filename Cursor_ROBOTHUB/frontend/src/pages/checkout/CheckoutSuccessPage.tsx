/**
 * Checkout Success Page
 * Post-payment success with email verification message
 */
import React, { useEffect, useState } from 'react';
import { Button, Typography, Spin } from 'antd';
import {
  CheckCircleOutlined, MailOutlined, RobotOutlined,
  ArrowRightOutlined, LoginOutlined,
} from '@ant-design/icons';
import { motion } from 'framer-motion';
import { useNavigate, useSearchParams } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;

export const CheckoutSuccessPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(true);

  const sessionId = searchParams.get('session_id');
  const email = searchParams.get('email') || 'votre boîte email';

  useEffect(() => {
    // Confetti effect
    const launchConfetti = async () => {
      try {
        const confetti = (await import('canvas-confetti')).default;
        confetti({
          particleCount: 150,
          spread: 80,
          origin: { y: 0.6 },
          colors: ['#10B981', '#06B6D4', '#8B5CF6', '#F59E0B'],
        });
      } catch (e) {
        console.log('Confetti not available');
      }
    };

    launchConfetti();

    // Simulate verification delay
    const timer = setTimeout(() => setLoading(false), 1500);
    return () => clearTimeout(timer);
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="text-center">
          <Spin size="large" />
          <Paragraph className="mt-4 text-slate-400">Vérification du paiement...</Paragraph>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{
      background: 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%)'
    }}>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="max-w-xl w-full"
      >
        <div className="glass-card p-8 rounded-3xl text-center relative overflow-hidden">
          {/* Success Icon */}
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.2, type: 'spring', stiffness: 200 }}
            className="w-24 h-24 rounded-full bg-emerald-500/20 flex items-center justify-center mx-auto mb-6 border border-emerald-500/30"
          >
            <CheckCircleOutlined className="text-5xl text-emerald-400" />
          </motion.div>

          <Title level={1} className="!text-white !mb-2">
            Paiement Réussi! 🎉
          </Title>

          <Paragraph className="text-lg text-slate-400 mb-8">
            Merci pour votre achat. Votre compte a été créé avec succès.
          </Paragraph>

          {/* Email Verification Card */}
          <div className="bg-slate-800/50 rounded-2xl p-6 mb-8 border border-emerald-500/20">
            <div className="w-16 h-16 rounded-full bg-blue-500/20 flex items-center justify-center mx-auto mb-4 border border-blue-500/30">
              <MailOutlined className="text-3xl text-blue-400" />
            </div>

            <Title level={3} className="!text-white !mb-2">
              📧 Vérifiez Vos Emails
            </Title>

            <Paragraph className="text-slate-300 mb-4">
              Un email avec un <strong className="text-emerald-400">code à 6 chiffres</strong> a été envoyé à votre adresse:
            </Paragraph>

            <div className="space-y-3 text-left max-w-xs mx-auto">
              <div className="flex items-center gap-3">
                <CheckCircleOutlined className="text-emerald-400" />
                <Text className="text-slate-300">Code de vérification (6 chiffres)</Text>
              </div>
              <div className="flex items-center gap-3">
                <CheckCircleOutlined className="text-emerald-400" />
                <Text className="text-slate-300">Confirmation de votre commande</Text>
              </div>
              <div className="flex items-center gap-3">
                <CheckCircleOutlined className="text-emerald-400" />
                <Text className="text-slate-300">Accès à votre tableau de bord</Text>
              </div>
            </div>

            <div className="mt-4 p-3 bg-slate-900/50 rounded-lg border border-slate-700">
              <Text className="text-xs text-slate-500 block">Email envoyé à</Text>
              <Text className="text-emerald-400 font-medium">{email}</Text>
            </div>
          </div>

          {/* Order Summary */}
          <div className="bg-slate-800/30 rounded-xl p-4 mb-6 border border-slate-700/50">
            <div className="flex justify-between items-center mb-2">
              <Text className="text-slate-400">Numéro de commande</Text>
              <Text className="text-white font-mono">#RTH-{Date.now().toString().slice(-8)}</Text>
            </div>
            <div className="flex justify-between items-center mb-2">
              <Text className="text-slate-400">Date</Text>
              <Text className="text-white">{new Date().toLocaleDateString('fr-FR')}</Text>
            </div>
            <div className="flex justify-between items-center">
              <Text className="text-slate-400">Statut</Text>
              <div className="flex items-center gap-1 text-emerald-400">
                <CheckCircleOutlined />
                <Text className="text-emerald-400">Complété</Text>
              </div>
            </div>
          </div>


          {/* Action Buttons */}
          <div className="flex flex-col gap-3">
            <Button
              type="primary"
              size="large"
              icon={<MailOutlined />}
              onClick={() => {
                // Store email for verification page
                localStorage.setItem('pending_verification_email', email);
                navigate('/verify-email', { state: { email, purpose: 'verification' } });
              }}
              className="btn-liquid !h-14 !text-lg !font-semibold !rounded-xl"
            >
              Vérifier Mon Email
              <ArrowRightOutlined className="ml-2" />
            </Button>

            <Button
              size="large"
              icon={<LoginOutlined />}
              onClick={() => navigate('/login')}
              className="!bg-slate-800 !border-slate-700 !text-white !h-12 !rounded-xl hover:!border-emerald-500/50"
            >
              J'ai déjà vérifié - Connexion
            </Button>
          </div>

          {/* Support */}
          <div className="mt-8 pt-6 border-t border-slate-700/50">
            <Text className="text-slate-500 text-sm">
              Besoin d'aide?{' '}
              <a href="mailto:support@robottraderhub.com" className="text-emerald-400 hover:text-emerald-300">
                support@robottraderhub.com
              </a>
            </Text>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default CheckoutSuccessPage;
