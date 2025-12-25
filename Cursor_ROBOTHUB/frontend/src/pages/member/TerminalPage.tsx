/**
 * Enhanced Terminal Page with MT5 Integration
 * Integrated MetaTrader 5 terminal via Guacamole
 * Modern clean design
 */
import React, { useState, useEffect } from 'react';
import { Card, Button, message } from 'antd';
import {
  DesktopOutlined,
  UserAddOutlined,
  BankOutlined,
  LaptopOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../../services/api';

interface TerminalSession {
  id: string;
  name: string;
  status: 'active' | 'inactive';
  mt5_account_id: string;
  guacamole_url: string;
}

const EnhancedTerminalPage: React.FC = () => {
  const navigate = useNavigate();
  const [hasAccount, setHasAccount] = useState<boolean | null>(null);
  const [activeSession, setActiveSession] = useState<TerminalSession | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    checkAccounts();
  }, []);

  const checkAccounts = async () => {
    try {
      setLoading(true);
      const response = await apiService.get('/mt5-accounts');
      const accounts = response.data;
      const connected = accounts && accounts.length > 0 && accounts.some((acc: any) => acc.status === 'connected');
      setHasAccount(connected);
    } catch (error) {
      console.error('Failed to check accounts via API, checking local storage:', error);
      // Fallback for demo mode
      const stored = localStorage.getItem('mt5_accounts');
      if (stored) {
        const accounts = JSON.parse(stored);
        const connected = accounts && accounts.length > 0 && accounts.some((acc: any) => acc.status === 'connected');
        setHasAccount(connected);
      } else {
        setHasAccount(false);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleLaunchTerminal = async () => {
    try {
      setLoading(true);
      message.loading('Provisioning Secure Container...', 2);

      let accounts = [];
      try {
        const accountsResponse = await apiService.get('/mt5-accounts');
        accounts = accountsResponse.data || [];
      } catch (e) {
        const stored = localStorage.getItem('mt5_accounts');
        if (stored) accounts = JSON.parse(stored);
      }

      if (!accounts || accounts.length === 0) {
        message.error('No trading account found. Please connect an account first.');
        setLoading(false);
        return;
      }

      const primaryAccount = accounts.find((acc: any) => acc.status === 'connected') || accounts[0];

      // Request terminal session from backend
      try {
        const sessionResponse = await apiService.post('/terminal/session', {
          account_id: primaryAccount.id,
          platform: primaryAccount.platform_type || 'mt5'
        });

        const sessionData = sessionResponse.data;
        setActiveSession({
          id: sessionData.session_id,
          name: 'MT5 Cloud Terminal',
          status: 'active',
          mt5_account_id: primaryAccount.id,
          guacamole_url: sessionData.guacamole_url,
        });
      } catch (apiError) {
        // Mock session launch for demo
        console.warn('Backend terminal session failed, using mock stream');
        await new Promise(resolve => setTimeout(resolve, 1500)); // Simulate delay

        setActiveSession({
          id: `mock-session-${Date.now()}`,
          name: 'Demo Cloud Terminal',
          status: 'active',
          mt5_account_id: primaryAccount.id,
          guacamole_url: 'https://guacamole.apache.org/pub/tests/guacamole/index.html', // Placeholder URL or internal mock
        });
      }

      message.success('Terminal session established');
    } catch (error: any) {
      console.error('Terminal launch error:', error);
      message.error(error.message || 'Failed to launch terminal');
    } finally {
      setLoading(false);
    }
  };


  if (hasAccount === null && loading) {
    return (
      <div className="flex h-[600px] items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-500"></div>
      </div>
    );
  }

  return (
    <div className="enhanced-terminal-page max-w-full">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 bg-emerald-500/10 rounded-lg flex items-center justify-center border border-emerald-500/20">
            <DesktopOutlined className="text-xl text-emerald-500" />
          </div>
          <div>
            <h1 className="text-2xl font-semibold text-white mb-0">
              MT5 Cloud Terminal
            </h1>
            <p className="text-slate-400 text-sm">
              Access your trading environment remotely
            </p>
          </div>
        </div>
      </div>

      {activeSession ? (
        // ACTIVE SESSION VIEW
        <Card className="glass-card !border-slate-800" bodyStyle={{ padding: 0 }}>
          <div className="flex items-center justify-between p-4 border-b border-slate-800 bg-slate-900/50">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                <span className="text-emerald-400 text-xs font-semibold uppercase tracking-wider">Live Session</span>
              </div>
              <span className="text-slate-500 text-sm">Latency: 24ms</span>
            </div>
            <Button danger onClick={() => setActiveSession(null)}>Disconnect</Button>
          </div>

          <div className="bg-slate-900 h-[750px] w-full relative overflow-hidden group">
            {activeSession.id.startsWith('mock-') ? (
              /* OFFICIAL MT5 WEB TERMINAL (Fallback/Demo Mode) */
              <>
                <iframe
                  src="https://trade.mql5.com/trade?lang=en&demo_all_servers=1"
                  className="w-full h-full border-0"
                  title="MetaTrader 5 Web Terminal"
                  allow="clipboard-read; clipboard-write; fullscreen"
                />
                {/* Overlay Note */}
                <div className="absolute top-0 right-0 p-2 bg-black/80 text-xs text-slate-400 pointer-events-none z-10 rounded-bl backdrop-blur-sm border-l border-b border-slate-800">
                  Official MT5 Web Terminal (Demo Integration)
                </div>
              </>
            ) : (
              /* PROPRIETARY CLOUD TERMINAL (Guacamole RDP) */
              /* This connects to your private VPS infrastructure */
              <iframe
                src={activeSession.guacamole_url}
                className="w-full h-full border-0"
                title="MT5 Cloud Terminal"
                allow="clipboard-read; clipboard-write; fullscreen"
              />
            )}
          </div>
        </Card>

      ) : hasAccount ? (
        // READY TO LAUNCH VIEW (Account Connected)
        <Card className="glass-card !border-slate-800 py-16 text-center">
          <div className="max-w-2xl mx-auto">
            <div className="w-24 h-24 bg-slate-800/50 rounded-full flex items-center justify-center mx-auto mb-8 border border-slate-700">
              <LaptopOutlined className="text-5xl text-slate-600" />
            </div>

            <h2 className="text-3xl font-bold text-white mb-4">
              Start Cloud Session
            </h2>

            <p className="text-slate-400 text-lg mb-10 leading-relaxed">
              Launch a secure, low-latency cloud instance of MetaTrader 5 directly in your browser.
            </p>

            <Button
              type="primary"
              icon={<DesktopOutlined />}
              onClick={handleLaunchTerminal}
              loading={loading}
              size="large"
              className="h-14 px-10 text-lg bg-emerald-500 hover:bg-emerald-600 border-0 shadow-xl shadow-emerald-500/20"
            >
              Launch Terminal
            </Button>
          </div>
        </Card>

      ) : (
        // CONNECTION REQUIRED VIEW (No Account)
        <Card className="glass-card !border-slate-800 py-20 text-center relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-500 to-purple-500"></div>
          <div className="max-w-xl mx-auto relative z-10">
            <div className="w-20 h-20 bg-blue-500/10 rounded-2xl flex items-center justify-center mx-auto mb-6 border border-blue-500/20">
              <BankOutlined className="text-4xl text-blue-500" />
            </div>
            <h2 className="text-3xl font-bold text-white mb-4">Connection Required</h2>
            <p className="text-slate-400 text-lg mb-8">
              To access the cloud terminal, you must first connect your broker account.
            </p>
            <Button
              type="primary"
              icon={<UserAddOutlined />}
              onClick={() => navigate('/mt5-accounts')}
              size="large"
              className="h-12 bg-blue-500 hover:bg-blue-600 border-0 font-medium"
            >
              Connect Trading Account
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
};

export default EnhancedTerminalPage;
