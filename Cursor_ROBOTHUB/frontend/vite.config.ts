import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // Vendor chunks
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'antd-vendor': ['antd'],
          'redux-vendor': ['@reduxjs/toolkit', 'react-redux'],
          // Route-based chunks
          'admin': [
            './src/pages/admin/AdminDashboardPage',
            './src/pages/admin/UserManagementPage',
            './src/pages/admin/SubscriptionManagementPage',
            './src/pages/admin/PaymentManagementPage',
            './src/pages/admin/RobotAdminPage',
            './src/pages/admin/SignalAdminPage',
            './src/pages/admin/SystemMonitorPage',
            './src/pages/admin/AuditLogsPage',
            './src/pages/admin/AdminSettingsPage',
          ],
          'member': [
            './src/pages/member/DashboardPage',
            './src/pages/member/RobotPage',
            './src/pages/member/TradesPage',
            './src/pages/member/SignalsPage',
            './src/pages/member/SettingsPage',
          ],
        },
      },
    },
    chunkSizeWarningLimit: 1000,
  },
  server: {
    port: 3001,
    proxy: {
      '/api': {
        target: 'http://localhost:3000',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://localhost:8765',
        ws: true,
      },
    },
  },
})
