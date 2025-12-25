/**
 * Wallet & Broker Connection Component
 * Handles MT5/MT4 broker and crypto wallet connections
 */
import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Button,
  Input,
  Select,
  Modal,
  Steps,
  message,
  Spin,
  Alert,
  Tabs,
  Switch,
  Divider,
} from 'antd';
import {
  WalletOutlined,
  SafetyCertificateOutlined,
  CheckCircleFilled,
  CloseCircleFilled,
  SyncOutlined,
  EyeOutlined,
  EyeInvisibleOutlined,
  LinkOutlined,
  DisconnectOutlined,
  GlobalOutlined,
} from '@ant-design/icons';
import { apiService } from '../../services/api';

interface WalletConnectProps {
  visible: boolean;
  onClose: () => void;
  onSuccess: (connection: BrokerConnection) => void;
}

interface BrokerConnection {
  id: string;
  type: 'mt5' | 'mt4' | 'crypto';
  broker: string;
  accountNumber: string;
  status: 'connected' | 'disconnected' | 'error';
  balance?: number;
  equity?: number;
  currency?: string;
}

const BROKERS = [
  { value: 'ic_markets', label: 'IC Markets', server: 'ICMarketsEU-MT5-01' },
  { value: 'pepperstone', label: 'Pepperstone', server: 'Pepperstone-MT5-Live' },
  { value: 'oanda', label: 'OANDA', server: 'OANDA-v20-Live-1' },
  { value: 'forex_com', label: 'FOREX.com', server: 'FOREX.com-Live' },
  { value: 'xm', label: 'XM', server: 'XMGlobal-MT5-1' },
  { value: 'fxpro', label: 'FxPro', server: 'FxPro-MT5 Live' },
  { value: 'roboforex', label: 'RoboForex', server: 'RoboForex-MT5' },
  { value: 'exness', label: 'Exness', server: 'Exness-MT5Real' },
];

const CRYPTO_WALLETS = [
  { value: 'metamask', label: 'MetaMask', icon: '🦊', color: '#E8831D' },
  { value: 'coinbase', label: 'Coinbase Wallet', icon: '🔵', color: '#0052FF' },
  { value: 'trust', label: 'Trust Wallet', icon: '🛡️', color: '#3375BB' },
  { value: 'phantom', label: 'Phantom', icon: '👻', color: '#AB9FF2' },
  { value: 'ledger', label: 'Ledger', icon: '🔒', color: '#000000' },
];

export const WalletConnect: React.FC<WalletConnectProps> = ({
  visible,
  onClose,
  onSuccess,
}) => {
  const [activeTab, setActiveTab] = useState<'broker' | 'crypto'>('broker');
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [testingConnection, setTestingConnection] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<'idle' | 'success' | 'error'>('idle');

  // Broker form data
  const [brokerData, setBrokerData] = useState({
    broker: '',
    server: '',
    accountNumber: '',
    password: '',
    platform: 'mt5' as 'mt5' | 'mt4',
  });

  // Crypto form data
  const [cryptoData, setCryptoData] = useState({
    wallet: '',
    address: '',
  });

  const resetForm = () => {
    setBrokerData({
      broker: '',
      server: '',
      accountNumber: '',
      password: '',
      platform: 'mt5',
    });
    setCryptoData({ wallet: '', address: '' });
    setCurrentStep(0);
    setConnectionStatus('idle');
  };

  const handleBrokerSelect = (value: string) => {
    const broker = BROKERS.find(b => b.value === value);
    setBrokerData(prev => ({
      ...prev,
      broker: value,
      server: broker?.server || '',
    }));
  };

  const testBrokerConnection = async () => {
    setTestingConnection(true);
    setConnectionStatus('idle');
    
    try {
      const response = await apiService.post('/api/trading/accounts/test', {
        broker: brokerData.broker,
        server: brokerData.server,
        login: brokerData.accountNumber,
        password: brokerData.password,
        platform: brokerData.platform,
      });
      
      if (response.data.success) {
        setConnectionStatus('success');
        message.success('Connection successful!');
      } else {
        setConnectionStatus('error');
        message.error(response.data.message || 'Connection failed');
      }
    } catch (error: any) {
      setConnectionStatus('error');
      message.error(error.response?.data?.detail || 'Connection test failed');
    } finally {
      setTestingConnection(false);
    }
  };

  const handleBrokerConnect = async () => {
    setLoading(true);
    
    try {
      const response = await apiService.post('/api/trading/accounts/connect', {
        broker: brokerData.broker,
        server: brokerData.server,
        login: brokerData.accountNumber,
        password: brokerData.password,
        platform: brokerData.platform,
      });
      
      onSuccess(response.data);
      message.success('Broker account connected successfully!');
      onClose();
      resetForm();
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to connect broker');
    } finally {
      setLoading(false);
    }
  };

  const handleCryptoConnect = async () => {
    if (!cryptoData.wallet) {
      message.error('Please select a wallet');
      return;
    }

    setLoading(true);
    
    try {
      // For MetaMask and other browser wallets
      if (cryptoData.wallet === 'metamask') {
        if (typeof window.ethereum !== 'undefined') {
          const accounts = await window.ethereum.request({ 
            method: 'eth_requestAccounts' 
          });
          setCryptoData(prev => ({ ...prev, address: accounts[0] }));
          
          const response = await apiService.post('/api/wallet/connect', {
            wallet: cryptoData.wallet,
            address: accounts[0],
          });
          
          onSuccess(response.data);
          message.success('Wallet connected successfully!');
          onClose();
          resetForm();
        } else {
          message.error('MetaMask is not installed');
        }
      } else {
        message.info('Please use the wallet app to scan the QR code');
      }
    } catch (error: any) {
      message.error(error.message || 'Failed to connect wallet');
    } finally {
      setLoading(false);
    }
  };

  const renderBrokerForm = () => (
    <div className="space-y-6">
      {/* Platform Selection */}
      <div>
        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">
          Trading Platform
        </label>
        <div className="grid grid-cols-2 gap-4">
          {['mt5', 'mt4'].map((platform) => (
            <button
              key={platform}
              onClick={() => setBrokerData(prev => ({ ...prev, platform: platform as 'mt5' | 'mt4' }))}
              className={`p-4 rounded-xl border-2 transition-all ${
                brokerData.platform === platform
                  ? 'border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20'
                  : 'border-slate-200 dark:border-slate-700 hover:border-emerald-300'
              }`}
            >
              <div className="text-2xl mb-1">{platform === 'mt5' ? '📊' : '📈'}</div>
              <div className="font-semibold">{platform.toUpperCase()}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Broker Selection */}
      <div>
        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">
          Select Broker
        </label>
        <Select
          size="large"
          placeholder="Choose your broker"
          value={brokerData.broker || undefined}
          onChange={handleBrokerSelect}
          className="w-full"
          showSearch
          optionFilterProp="label"
          options={BROKERS}
        />
      </div>

      {/* Server */}
      <div>
        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">
          Server
        </label>
        <Input
          size="large"
          placeholder="e.g., ICMarketsEU-MT5-01"
          value={brokerData.server}
          onChange={(e) => setBrokerData(prev => ({ ...prev, server: e.target.value }))}
          prefix={<GlobalOutlined className="text-slate-400" />}
        />
      </div>

      {/* Account Number */}
      <div>
        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">
          Account Number
        </label>
        <Input
          size="large"
          placeholder="Your trading account number"
          value={brokerData.accountNumber}
          onChange={(e) => setBrokerData(prev => ({ ...prev, accountNumber: e.target.value }))}
        />
      </div>

      {/* Password */}
      <div>
        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">
          Password
        </label>
        <Input.Password
          size="large"
          placeholder="Your trading password"
          value={brokerData.password}
          onChange={(e) => setBrokerData(prev => ({ ...prev, password: e.target.value }))}
          visibilityToggle={{
            visible: showPassword,
            onVisibleChange: setShowPassword,
          }}
        />
      </div>

      {/* Security Notice */}
      <Alert
        type="info"
        showIcon
        icon={<SafetyCertificateOutlined />}
        message="Secure Connection"
        description="Your credentials are encrypted using AES-256-GCM and never stored in plain text. We only use them to connect to your broker."
        className="rounded-xl"
      />

      {/* Connection Status */}
      {connectionStatus !== 'idle' && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Alert
            type={connectionStatus === 'success' ? 'success' : 'error'}
            showIcon
            icon={connectionStatus === 'success' ? <CheckCircleFilled /> : <CloseCircleFilled />}
            message={connectionStatus === 'success' ? 'Connection Verified' : 'Connection Failed'}
            description={
              connectionStatus === 'success'
                ? 'Your broker credentials are valid. You can proceed to connect.'
                : 'Please check your credentials and try again.'
            }
            className="rounded-xl"
          />
        </motion.div>
      )}

      {/* Action Buttons */}
      <div className="flex gap-4">
        <Button
          size="large"
          onClick={testBrokerConnection}
          loading={testingConnection}
          disabled={!brokerData.broker || !brokerData.accountNumber || !brokerData.password}
          className="flex-1 h-12 rounded-xl"
        >
          <SyncOutlined spin={testingConnection} />
          Test Connection
        </Button>
        <Button
          type="primary"
          size="large"
          onClick={handleBrokerConnect}
          loading={loading}
          disabled={connectionStatus !== 'success'}
          className="flex-1 h-12 rounded-xl bg-gradient-to-r from-emerald-500 to-emerald-600"
        >
          <LinkOutlined />
          Connect Broker
        </Button>
      </div>
    </div>
  );

  const renderCryptoForm = () => (
    <div className="space-y-6">
      {/* Wallet Selection */}
      <div>
        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-3">
          Select Wallet
        </label>
        <div className="grid grid-cols-2 gap-3">
          {CRYPTO_WALLETS.map((wallet) => (
            <button
              key={wallet.value}
              onClick={() => setCryptoData(prev => ({ ...prev, wallet: wallet.value }))}
              className={`p-4 rounded-xl border-2 transition-all text-left ${
                cryptoData.wallet === wallet.value
                  ? 'border-emerald-500 bg-emerald-50 dark:bg-emerald-900/20'
                  : 'border-slate-200 dark:border-slate-700 hover:border-emerald-300'
              }`}
            >
              <div className="flex items-center gap-3">
                <span className="text-2xl">{wallet.icon}</span>
                <div>
                  <div className="font-semibold text-slate-800 dark:text-white">
                    {wallet.label}
                  </div>
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>

      {cryptoData.wallet && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-4"
        >
          {/* Instructions based on wallet type */}
          {cryptoData.wallet === 'metamask' ? (
            <Alert
              type="info"
              showIcon
              message="Connect with MetaMask"
              description="Click the button below to connect your MetaMask wallet. A popup will appear asking for permission."
              className="rounded-xl"
            />
          ) : (
            <div className="text-center p-8 bg-slate-50 dark:bg-slate-800 rounded-xl">
              <div className="text-6xl mb-4">📱</div>
              <p className="text-slate-600 dark:text-slate-400 mb-4">
                Scan this QR code with your {CRYPTO_WALLETS.find(w => w.value === cryptoData.wallet)?.label} app
              </p>
              <div className="w-48 h-48 mx-auto bg-white p-4 rounded-xl shadow-lg">
                {/* QR Code placeholder */}
                <div className="w-full h-full bg-slate-200 flex items-center justify-center">
                  <span className="text-slate-400">QR Code</span>
                </div>
              </div>
            </div>
          )}

          {cryptoData.address && (
            <Alert
              type="success"
              showIcon
              icon={<CheckCircleFilled />}
              message="Wallet Connected"
              description={`Connected address: ${cryptoData.address.slice(0, 6)}...${cryptoData.address.slice(-4)}`}
              className="rounded-xl"
            />
          )}

          <Button
            type="primary"
            size="large"
            block
            onClick={handleCryptoConnect}
            loading={loading}
            className="h-12 rounded-xl bg-gradient-to-r from-emerald-500 to-emerald-600"
          >
            <WalletOutlined />
            {cryptoData.wallet === 'metamask' ? 'Connect MetaMask' : 'Confirm Connection'}
          </Button>
        </motion.div>
      )}
    </div>
  );

  return (
    <Modal
      open={visible}
      onCancel={onClose}
      footer={null}
      width={560}
      title={
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-to-br from-emerald-500 to-emerald-600 rounded-xl flex items-center justify-center">
            <WalletOutlined className="text-white text-lg" />
          </div>
          <div>
            <div className="font-semibold text-lg">Connect Account</div>
            <div className="text-sm text-slate-500 font-normal">
              Link your broker or crypto wallet
            </div>
          </div>
        </div>
      }
      className="wallet-connect-modal"
    >
      <Tabs
        activeKey={activeTab}
        onChange={(key) => setActiveTab(key as 'broker' | 'crypto')}
        items={[
          {
            key: 'broker',
            label: (
              <span className="flex items-center gap-2">
                <span>📊</span>
                MT5/MT4 Broker
              </span>
            ),
            children: renderBrokerForm(),
          },
          {
            key: 'crypto',
            label: (
              <span className="flex items-center gap-2">
                <span>🪙</span>
                Crypto Wallet
              </span>
            ),
            children: renderCryptoForm(),
          },
        ]}
      />
    </Modal>
  );
};

// Add ethereum type for window
declare global {
  interface Window {
    ethereum?: {
      request: (args: { method: string }) => Promise<any>;
      isMetaMask?: boolean;
    };
  }
}

export default WalletConnect;

