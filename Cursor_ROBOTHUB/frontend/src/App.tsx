/**
 * Main App Component
 * Application routing and providers
 */
import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider, theme } from 'antd';
import { AuthProvider } from './context/AuthProvider';
import ErrorBoundary from './components/common/ErrorBoundary';
import LoadingSpinner from './components/common/LoadingSpinner';
import ProtectedRoute, { AdminRoute } from './components/common/ProtectedRoute';

// Layouts
const MainLayout = lazy(() => import('./components/layout/MainLayout'));
const AdminLayout = lazy(() => import('./components/layout/AdminLayout'));

// Public Pages
const LandingPage = lazy(() => import('./pages/public/LandingPage'));
const PricingPage = lazy(() => import('./pages/public/PricingPage'));
const AboutPage = lazy(() => import('./pages/public/AboutPage'));
const ContactPage = lazy(() => import('./pages/public/ContactPage'));
const TermsPage = lazy(() => import('./pages/public/TermsPage'));
const PrivacyPage = lazy(() => import('./pages/public/PrivacyPage'));
const LeaderboardPage = lazy(() => import('./pages/public/LeaderboardPage'));

// Auth Pages
const LoginPage = lazy(() => import('./pages/auth/LoginPage'));
const RegisterPage = lazy(() => import('./pages/auth/RegisterPage'));
const ForgotPasswordPage = lazy(() => import('./pages/auth/ForgotPasswordPage'));
const ResetPasswordPage = lazy(() => import('./pages/auth/ResetPasswordPage'));
const SetPasswordPage = lazy(() => import('./pages/auth/SetPasswordPage'));

// Member Pages
const DashboardPage = lazy(() => import('./pages/member/DashboardPage'));
const RobotPage = lazy(() => import('./pages/member/RobotPage'));
const SignalsPage = lazy(() => import('./pages/member/SignalsPage'));
const TradesPage = lazy(() => import('./pages/member/TradesPage'));
const TerminalPage = lazy(() => import('./pages/member/TerminalPage'));
const CopyTradingPage = lazy(() => import('./pages/member/CopyTradingPage'));
const WalletPage = lazy(() => import('./pages/member/WalletPage'));
const CommunityPage = lazy(() => import('./pages/member/CommunityPage'));
const ReferralPage = lazy(() => import('./pages/member/ReferralPage'));
const SupportPage = lazy(() => import('./pages/member/SupportPage'));
const HelpCenterPage = lazy(() => import('./pages/member/HelpCenterPage'));
const SettingsPage = lazy(() => import('./pages/member/SettingsPage'));
const TradingAccountsPage = lazy(() => import('./pages/member/TradingAccountsPage'));
const TradeAnalyticsPage = lazy(() => import('./pages/member/TradeAnalyticsPage'));
const VerificationPage = lazy(() => import('./pages/member/VerificationPage'));
const ApiKeysPage = lazy(() => import('./pages/member/ApiKeysPage'));
const MemberFinancePage = lazy(() => import('./pages/member/FinancePage'));
const MemberAnalyticsPage = lazy(() => import('./pages/member/AnalyticsPage'));
const MT5AccountsPage = lazy(() => import('./pages/member/MT5AccountsPage'));
const RobotConfigurationPage = lazy(() => import('./pages/member/RobotConfigurationPage'));
const RobotPerformancePage = lazy(() => import('./pages/member/RobotPerformancePage'));
const MemberSandboxPage = lazy(() => import('./pages/member/SandboxPage'));
const BrokerGuidePage = lazy(() => import('./pages/member/BrokerGuidePage'));

// Checkout
const CheckoutPage = lazy(() => import('./pages/checkout/CheckoutPage'));
const CheckoutSuccessPage = lazy(() => import('./pages/checkout/CheckoutSuccessPage'));
const CheckoutCancelPage = lazy(() => import('./pages/checkout/CancelPage'));

// Onboarding
const OnboardingFlow = lazy(() => import('./pages/onboarding/OnboardingFlow'));

// Admin Pages
const AdminDashboardPage = lazy(() => import('./pages/admin/AdminDashboardPage'));
const ClientsPage = lazy(() => import('./pages/admin/ClientsPage'));
const UserDetailPage = lazy(() => import('./pages/admin/UserDetailPage'));
const ProductsPage = lazy(() => import('./pages/admin/ProductsPage'));
const SubscriptionManagementPage = lazy(() => import('./pages/admin/SubscriptionManagementPage'));
const FinancePage = lazy(() => import('./pages/admin/FinancePage'));
const CouponsPage = lazy(() => import('./pages/admin/CouponsPage'));
const RobotAdminPage = lazy(() => import('./pages/admin/RobotAdminPage'));
const SignalAdminPage = lazy(() => import('./pages/admin/SignalAdminPage'));
const SandboxPage = lazy(() => import('./pages/admin/SandboxPage'));
const SystemMonitorPage = lazy(() => import('./pages/admin/SystemMonitorPage'));
const AuditLogsPage = lazy(() => import('./pages/admin/AuditLogsPage'));
const AdminSettingsPage = lazy(() => import('./pages/admin/AdminSettingsPage'));
const AffiliatesPage = lazy(() => import('./pages/admin/AffiliatesPage'));
const SupportTicketsPage = lazy(() => import('./pages/admin/SupportTicketsPage'));
const MonitoringPage = lazy(() => import('./pages/admin/MonitoringPage'));
const RobotMonitoringPage = lazy(() => import('./pages/admin/RobotMonitoringPage'));
const RobotManagementPage = lazy(() => import('./pages/admin/RobotManagementPage'));

// Auth Pages - Additional
const EmailVerificationPage = lazy(() => import('./pages/auth/EmailVerificationPage'));

// Antd theme configuration
const antdTheme = {
  algorithm: theme.darkAlgorithm,
  token: {
    colorPrimary: '#10b981',
    colorBgContainer: '#1e293b',
    colorBgElevated: '#1e293b',
    colorBorder: '#334155',
    borderRadius: 8,
  },
};

const App: React.FC = () => {
  return (
    <ErrorBoundary>
      <ConfigProvider theme={antdTheme}>
        <AuthProvider>
          <BrowserRouter>
            <Suspense fallback={<LoadingSpinner fullScreen message="Loading..." />}>
              <Routes>
                {/* Public Routes */}
                <Route path="/" element={<LandingPage />} />
                <Route path="/pricing" element={<PricingPage />} />
                <Route path="/about" element={<AboutPage />} />
                <Route path="/contact" element={<ContactPage />} />
                <Route path="/terms" element={<TermsPage />} />
                <Route path="/leaderboard" element={<LeaderboardPage />} />
                <Route path="/privacy" element={<PrivacyPage />} />

                {/* Auth Routes */}
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/set-password" element={<SetPasswordPage />} />
                <Route path="/verify-email" element={<EmailVerificationPage />} />

                {/* Checkout */}
                <Route path="/checkout" element={<CheckoutPage />} />
                <Route path="/checkout/success" element={<CheckoutSuccessPage />} />
                <Route path="/checkout/cancel" element={<CheckoutCancelPage />} />

                {/* Onboarding */}
                <Route
                  path="/onboarding"
                  element={
                    <ProtectedRoute>
                      <OnboardingFlow />
                    </ProtectedRoute>
                  }
                />

                {/* Member Routes */}
                <Route
                  element={
                    <ProtectedRoute>
                      <MainLayout />
                    </ProtectedRoute>
                  }
                >
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/robot" element={<RobotPage />} />
                  <Route path="/robot/configuration" element={<RobotConfigurationPage />} />
                  <Route path="/robot/performance" element={<RobotPerformancePage />} />
                  <Route path="/mt5-accounts" element={<MT5AccountsPage />} />
                  <Route path="/signals" element={<SignalsPage />} />
                  <Route path="/trades" element={<TradesPage />} />
                  <Route path="/terminal" element={<TerminalPage />} />
                  <Route path="/sandbox" element={<MemberSandboxPage />} />
                  <Route path="/copy-trading" element={<CopyTradingPage />} />
                  <Route path="/wallet" element={<WalletPage />} />
                  <Route path="/community" element={<CommunityPage />} />
                  <Route path="/referral" element={<ReferralPage />} />
                  <Route path="/support" element={<SupportPage />} />
                  <Route path="/help" element={<HelpCenterPage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                  <Route path="/trading-accounts" element={<TradingAccountsPage />} />
                  <Route path="/analytics" element={<TradeAnalyticsPage />} />
                  <Route path="/verification" element={<VerificationPage />} />
                  <Route path="/api-keys" element={<ApiKeysPage />} />
                  <Route path="/finance" element={<MemberFinancePage />} />
                  <Route path="/member-analytics" element={<MemberAnalyticsPage />} />
                  <Route path="/broker-guide" element={<BrokerGuidePage />} />
                </Route>

                {/* Admin Routes */}
                <Route
                  element={
                    <AdminRoute>
                      <AdminLayout />
                    </AdminRoute>
                  }
                >
                  <Route path="/admin" element={<AdminDashboardPage />} />
                  <Route path="/admin/clients" element={<ClientsPage />} />
                  <Route path="/admin/clients/:userId" element={<UserDetailPage />} />
                  <Route path="/admin/products" element={<ProductsPage />} />
                  <Route path="/admin/subscriptions" element={<SubscriptionManagementPage />} />
                  <Route path="/admin/finance" element={<FinancePage />} />
                  <Route path="/admin/coupons" element={<CouponsPage />} />
                  <Route path="/admin/robots" element={<RobotAdminPage />} />
                  <Route path="/admin/signals" element={<SignalAdminPage />} />
                  <Route path="/admin/sandbox" element={<SandboxPage />} />
                  <Route path="/admin/monitoring" element={<SystemMonitorPage />} />
                  <Route path="/admin/advanced-monitoring" element={<MonitoringPage />} />
                  <Route path="/admin/audit-logs" element={<AuditLogsPage />} />
                  <Route path="/admin/settings" element={<AdminSettingsPage />} />
                  <Route path="/admin/affiliates" element={<AffiliatesPage />} />
                  <Route path="/admin/support-tickets" element={<SupportTicketsPage />} />
                  <Route path="/admin/robot-monitoring" element={<RobotMonitoringPage />} />
                  <Route path="/admin/robots/manage" element={<RobotManagementPage />} />
                </Route>

                {/* Fallback */}
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </BrowserRouter>
        </AuthProvider>
      </ConfigProvider>
    </ErrorBoundary>
  );
};

export default App;
