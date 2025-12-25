/**
 * Dashboard Screen
 */
import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  RefreshControl,
  TouchableOpacity,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import api from '../services/api';

interface DashboardStats {
  balance: number;
  equity: number;
  todayPnL: number;
  todayPnLPercent: number;
  openTrades: number;
  robotStatus: string;
}

export default function DashboardScreen() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await api.get('/user/dashboard-stats');
      setStats(response.data);
    } catch (error) {
      // Use mock data
      setStats({
        balance: 10250.0,
        equity: 10450.0,
        todayPnL: 125.5,
        todayPnLPercent: 1.23,
        openTrades: 3,
        robotStatus: 'running',
      });
    }
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await fetchStats();
    setRefreshing(false);
  };

  return (
    <ScrollView
      style={styles.container}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#10b981" />}
    >
      {/* Welcome */}
      <Text style={styles.welcome}>Welcome back! 👋</Text>

      {/* Stats Cards */}
      <View style={styles.statsGrid}>
        <LinearGradient colors={['#059669', '#10b981']} style={styles.statCard}>
          <Ionicons name="wallet-outline" size={24} color="#fff" />
          <Text style={styles.statLabel}>Balance</Text>
          <Text style={styles.statValue}>${stats?.balance.toLocaleString() || '0'}</Text>
        </LinearGradient>

        <LinearGradient colors={['#0284c7', '#0ea5e9']} style={styles.statCard}>
          <Ionicons name="bar-chart-outline" size={24} color="#fff" />
          <Text style={styles.statLabel}>Equity</Text>
          <Text style={styles.statValue}>${stats?.equity.toLocaleString() || '0'}</Text>
        </LinearGradient>
      </View>

      <View style={styles.statsGrid}>
        <View style={[styles.statCard, styles.pnlCard, stats?.todayPnL && stats.todayPnL >= 0 ? styles.pnlPositive : styles.pnlNegative]}>
          <Ionicons name={stats?.todayPnL && stats.todayPnL >= 0 ? 'trending-up' : 'trending-down'} size={24} color="#fff" />
          <Text style={styles.statLabel}>Today's P&L</Text>
          <Text style={styles.statValue}>
            {stats?.todayPnL && stats.todayPnL >= 0 ? '+' : ''}${stats?.todayPnL.toFixed(2) || '0'}
          </Text>
          <Text style={styles.statPercent}>({stats?.todayPnLPercent.toFixed(2) || '0'}%)</Text>
        </View>

        <View style={[styles.statCard, styles.darkCard]}>
          <Ionicons name="layers-outline" size={24} color="#10b981" />
          <Text style={styles.statLabel}>Open Trades</Text>
          <Text style={styles.statValueDark}>{stats?.openTrades || 0}</Text>
        </View>
      </View>

      {/* Robot Status */}
      <View style={styles.robotCard}>
        <View style={styles.robotHeader}>
          <View style={styles.robotInfo}>
            <Ionicons name="hardware-chip" size={28} color="#10b981" />
            <View style={styles.robotTextContainer}>
              <Text style={styles.robotTitle}>Trading Robot</Text>
              <View style={styles.statusContainer}>
                <View style={[styles.statusDot, stats?.robotStatus === 'running' && styles.statusDotActive]} />
                <Text style={styles.robotStatus}>{stats?.robotStatus?.toUpperCase() || 'STOPPED'}</Text>
              </View>
            </View>
          </View>
          <TouchableOpacity
            style={[styles.robotButton, stats?.robotStatus === 'running' ? styles.stopButton : styles.startButton]}
          >
            <Ionicons name={stats?.robotStatus === 'running' ? 'stop' : 'play'} size={20} color="#fff" />
          </TouchableOpacity>
        </View>
      </View>

      {/* Quick Actions */}
      <Text style={styles.sectionTitle}>Quick Actions</Text>
      <View style={styles.actionsGrid}>
        {[
          { icon: 'hardware-chip-outline', label: 'Robot', color: '#10b981' },
          { icon: 'pulse-outline', label: 'Signals', color: '#f59e0b' },
          { icon: 'wallet-outline', label: 'Wallet', color: '#3b82f6' },
          { icon: 'settings-outline', label: 'Settings', color: '#8b5cf6' },
        ].map((action, index) => (
          <TouchableOpacity key={index} style={styles.actionButton}>
            <View style={[styles.actionIcon, { backgroundColor: `${action.color}20` }]}>
              <Ionicons name={action.icon as any} size={24} color={action.color} />
            </View>
            <Text style={styles.actionLabel}>{action.label}</Text>
          </TouchableOpacity>
        ))}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
    padding: 16,
  },
  welcome: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 24,
  },
  statsGrid: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 12,
  },
  statCard: {
    flex: 1,
    borderRadius: 16,
    padding: 16,
  },
  darkCard: {
    backgroundColor: '#1e293b',
  },
  pnlCard: {
    backgroundColor: '#1e293b',
  },
  pnlPositive: {
    borderLeftWidth: 4,
    borderLeftColor: '#10b981',
  },
  pnlNegative: {
    borderLeftWidth: 4,
    borderLeftColor: '#ef4444',
  },
  statLabel: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 12,
    marginTop: 8,
  },
  statValue: {
    color: '#fff',
    fontSize: 20,
    fontWeight: 'bold',
    marginTop: 4,
  },
  statValueDark: {
    color: '#fff',
    fontSize: 20,
    fontWeight: 'bold',
    marginTop: 4,
  },
  statPercent: {
    color: 'rgba(255,255,255,0.5)',
    fontSize: 12,
  },
  robotCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginTop: 12,
    marginBottom: 24,
  },
  robotHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  robotInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  robotTextContainer: {},
  robotTitle: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  statusContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 4,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#64748b',
  },
  statusDotActive: {
    backgroundColor: '#10b981',
  },
  robotStatus: {
    color: '#94a3b8',
    fontSize: 12,
  },
  robotButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
  },
  startButton: {
    backgroundColor: '#10b981',
  },
  stopButton: {
    backgroundColor: '#ef4444',
  },
  sectionTitle: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 16,
  },
  actionsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  actionButton: {
    width: '47%',
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    alignItems: 'center',
  },
  actionIcon: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  actionLabel: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '500',
  },
});

