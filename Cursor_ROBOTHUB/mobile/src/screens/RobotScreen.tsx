/**
 * Robot Screen
 */
import React, { useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  Switch,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import Slider from '@react-native-community/slider';

export default function RobotScreen() {
  const [robotEnabled, setRobotEnabled] = useState(true);
  const [riskPerTrade, setRiskPerTrade] = useState(2);
  const [maxDrawdown, setMaxDrawdown] = useState(10);
  const [trailingStop, setTrailingStop] = useState(true);
  const [newsFilter, setNewsFilter] = useState(true);

  return (
    <ScrollView style={styles.container}>
      {/* Status Card */}
      <View style={styles.statusCard}>
        <View style={styles.statusHeader}>
          <View style={styles.statusInfo}>
            <View style={[styles.statusDot, robotEnabled && styles.statusDotActive]} />
            <Text style={styles.statusText}>
              {robotEnabled ? 'Robot Running' : 'Robot Stopped'}
            </Text>
          </View>
          <Switch
            value={robotEnabled}
            onValueChange={setRobotEnabled}
            trackColor={{ false: '#334155', true: '#10b981' }}
            thumbColor="#fff"
          />
        </View>

        <View style={styles.statsRow}>
          <View style={styles.statItem}>
            <Text style={styles.statValue}>24</Text>
            <Text style={styles.statLabel}>Trades Today</Text>
          </View>
          <View style={styles.statItem}>
            <Text style={[styles.statValue, styles.positive]}>+$125.50</Text>
            <Text style={styles.statLabel}>Today's P&L</Text>
          </View>
          <View style={styles.statItem}>
            <Text style={styles.statValue}>72%</Text>
            <Text style={styles.statLabel}>Win Rate</Text>
          </View>
        </View>
      </View>

      {/* Risk Management */}
      <Text style={styles.sectionTitle}>Risk Management</Text>
      <View style={styles.settingsCard}>
        <View style={styles.sliderContainer}>
          <View style={styles.sliderHeader}>
            <Text style={styles.sliderLabel}>Risk per Trade</Text>
            <Text style={styles.sliderValue}>{riskPerTrade}%</Text>
          </View>
          <View style={styles.sliderWrapper}>
            <Text style={styles.sliderMark}>0.5%</Text>
            <View style={styles.slider}>
              {/* Slider placeholder - would use @react-native-community/slider */}
              <View style={[styles.sliderTrack, { width: `${(riskPerTrade / 10) * 100}%` }]} />
            </View>
            <Text style={styles.sliderMark}>10%</Text>
          </View>
        </View>

        <View style={styles.sliderContainer}>
          <View style={styles.sliderHeader}>
            <Text style={styles.sliderLabel}>Max Drawdown</Text>
            <Text style={styles.sliderValue}>{maxDrawdown}%</Text>
          </View>
          <View style={styles.sliderWrapper}>
            <Text style={styles.sliderMark}>5%</Text>
            <View style={styles.slider}>
              <View style={[styles.sliderTrack, { width: `${(maxDrawdown / 30) * 100}%` }]} />
            </View>
            <Text style={styles.sliderMark}>30%</Text>
          </View>
        </View>
      </View>

      {/* Trading Settings */}
      <Text style={styles.sectionTitle}>Trading Settings</Text>
      <View style={styles.settingsCard}>
        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="analytics-outline" size={24} color="#10b981" />
            <Text style={styles.settingLabel}>Trailing Stop</Text>
          </View>
          <Switch
            value={trailingStop}
            onValueChange={setTrailingStop}
            trackColor={{ false: '#334155', true: '#10b981' }}
            thumbColor="#fff"
          />
        </View>

        <View style={styles.divider} />

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="newspaper-outline" size={24} color="#f59e0b" />
            <Text style={styles.settingLabel}>Avoid News Events</Text>
          </View>
          <Switch
            value={newsFilter}
            onValueChange={setNewsFilter}
            trackColor={{ false: '#334155', true: '#10b981' }}
            thumbColor="#fff"
          />
        </View>
      </View>

      {/* Trading Pairs */}
      <Text style={styles.sectionTitle}>Active Pairs</Text>
      <View style={styles.pairsCard}>
        {['EUR/USD', 'GBP/USD', 'USD/JPY', 'AUD/USD'].map((pair, index) => (
          <View key={pair} style={[styles.pairItem, index > 0 && styles.pairItemBorder]}>
            <Text style={styles.pairName}>{pair}</Text>
            <Ionicons name="checkmark-circle" size={24} color="#10b981" />
          </View>
        ))}
      </View>

      {/* Save Button */}
      <TouchableOpacity style={styles.saveButton}>
        <Text style={styles.saveButtonText}>Save Configuration</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
    padding: 16,
  },
  statusCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginBottom: 24,
  },
  statusHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  statusInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  statusDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: '#64748b',
  },
  statusDotActive: {
    backgroundColor: '#10b981',
  },
  statusText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  statItem: {
    alignItems: 'center',
  },
  statValue: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
  },
  positive: {
    color: '#10b981',
  },
  statLabel: {
    color: '#94a3b8',
    fontSize: 12,
    marginTop: 4,
  },
  sectionTitle: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 12,
  },
  settingsCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginBottom: 24,
  },
  sliderContainer: {
    marginBottom: 24,
  },
  sliderHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  sliderLabel: {
    color: '#fff',
    fontSize: 14,
  },
  sliderValue: {
    color: '#10b981',
    fontSize: 14,
    fontWeight: 'bold',
  },
  sliderWrapper: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  slider: {
    flex: 1,
    height: 4,
    backgroundColor: '#334155',
    borderRadius: 2,
  },
  sliderTrack: {
    height: 4,
    backgroundColor: '#10b981',
    borderRadius: 2,
  },
  sliderMark: {
    color: '#64748b',
    fontSize: 10,
  },
  settingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
  },
  settingInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  settingLabel: {
    color: '#fff',
    fontSize: 14,
  },
  divider: {
    height: 1,
    backgroundColor: '#334155',
  },
  pairsCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginBottom: 24,
  },
  pairItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
  },
  pairItemBorder: {
    borderTopWidth: 1,
    borderTopColor: '#334155',
  },
  pairName: {
    color: '#fff',
    fontSize: 14,
  },
  saveButton: {
    backgroundColor: '#10b981',
    borderRadius: 12,
    paddingVertical: 16,
    alignItems: 'center',
    marginBottom: 32,
  },
  saveButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
});

