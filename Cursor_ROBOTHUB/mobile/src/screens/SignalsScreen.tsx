/**
 * Signals Screen
 */
import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  RefreshControl,
  TouchableOpacity,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';

interface Signal {
  id: string;
  pair: string;
  type: 'buy' | 'sell';
  entry: number;
  stopLoss: number;
  takeProfit: number[];
  status: 'active' | 'closed';
  result?: number;
}

export default function SignalsScreen() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchSignals();
  }, []);

  const fetchSignals = async () => {
    // Mock data
    setSignals([
      { id: '1', pair: 'EUR/USD', type: 'buy', entry: 1.0855, stopLoss: 1.0820, takeProfit: [1.0890, 1.0920], status: 'active' },
      { id: '2', pair: 'GBP/USD', type: 'sell', entry: 1.2650, stopLoss: 1.2700, takeProfit: [1.2600], status: 'closed', result: 45 },
      { id: '3', pair: 'USD/JPY', type: 'buy', entry: 149.50, stopLoss: 149.00, takeProfit: [150.00], status: 'closed', result: -35 },
    ]);
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await fetchSignals();
    setRefreshing(false);
  };

  const renderSignal = ({ item }: { item: Signal }) => (
    <View style={styles.signalCard}>
      <View style={styles.signalHeader}>
        <View style={styles.pairContainer}>
          <View style={[styles.typeIndicator, item.type === 'buy' ? styles.buyType : styles.sellType]} />
          <Text style={styles.pairText}>{item.pair}</Text>
        </View>
        <View style={[styles.statusBadge, item.status === 'active' ? styles.activeBadge : styles.closedBadge]}>
          <Text style={styles.statusText}>{item.status.toUpperCase()}</Text>
        </View>
      </View>

      <View style={styles.signalDetails}>
        <View style={styles.detailRow}>
          <Text style={styles.detailLabel}>Entry</Text>
          <Text style={styles.detailValue}>{item.entry}</Text>
        </View>
        <View style={styles.detailRow}>
          <Text style={styles.detailLabel}>Stop Loss</Text>
          <Text style={[styles.detailValue, styles.slValue]}>{item.stopLoss}</Text>
        </View>
        <View style={styles.detailRow}>
          <Text style={styles.detailLabel}>Take Profit</Text>
          <Text style={[styles.detailValue, styles.tpValue]}>{item.takeProfit.join(' / ')}</Text>
        </View>
        {item.result !== undefined && (
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>Result</Text>
            <Text style={[styles.detailValue, item.result >= 0 ? styles.positive : styles.negative]}>
              {item.result >= 0 ? '+' : ''}{item.result} pips
            </Text>
          </View>
        )}
      </View>

      <View style={styles.signalType}>
        <Ionicons
          name={item.type === 'buy' ? 'trending-up' : 'trending-down'}
          size={20}
          color={item.type === 'buy' ? '#10b981' : '#ef4444'}
        />
        <Text style={[styles.typeText, item.type === 'buy' ? styles.buyText : styles.sellText]}>
          {item.type.toUpperCase()}
        </Text>
      </View>
    </View>
  );

  return (
    <View style={styles.container}>
      {/* Stats */}
      <View style={styles.statsRow}>
        <View style={styles.statCard}>
          <Text style={styles.statValue}>156</Text>
          <Text style={styles.statLabel}>Signals</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={[styles.statValue, styles.positive]}>72%</Text>
          <Text style={styles.statLabel}>Win Rate</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={[styles.statValue, styles.positive]}>+45</Text>
          <Text style={styles.statLabel}>Avg Win</Text>
        </View>
      </View>

      {/* Signals List */}
      <FlatList
        data={signals}
        renderItem={renderSignal}
        keyExtractor={(item) => item.id}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#10b981" />
        }
        contentContainerStyle={styles.listContent}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="pulse" size={48} color="#64748b" />
            <Text style={styles.emptyText}>No signals available</Text>
          </View>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
    padding: 16,
  },
  statsRow: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 16,
  },
  statCard: {
    flex: 1,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    padding: 12,
    alignItems: 'center',
  },
  statValue: {
    color: '#fff',
    fontSize: 20,
    fontWeight: 'bold',
  },
  statLabel: {
    color: '#94a3b8',
    fontSize: 12,
    marginTop: 4,
  },
  positive: {
    color: '#10b981',
  },
  negative: {
    color: '#ef4444',
  },
  listContent: {
    paddingBottom: 16,
  },
  signalCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
  },
  signalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  pairContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  typeIndicator: {
    width: 4,
    height: 24,
    borderRadius: 2,
  },
  buyType: {
    backgroundColor: '#10b981',
  },
  sellType: {
    backgroundColor: '#ef4444',
  },
  pairText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
  },
  statusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  activeBadge: {
    backgroundColor: '#3b82f620',
  },
  closedBadge: {
    backgroundColor: '#64748b20',
  },
  statusText: {
    color: '#94a3b8',
    fontSize: 10,
    fontWeight: 'bold',
  },
  signalDetails: {
    borderTopWidth: 1,
    borderTopColor: '#334155',
    paddingTop: 12,
  },
  detailRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  detailLabel: {
    color: '#94a3b8',
    fontSize: 14,
  },
  detailValue: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '500',
  },
  slValue: {
    color: '#ef4444',
  },
  tpValue: {
    color: '#10b981',
  },
  signalType: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginTop: 8,
  },
  typeText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  buyText: {
    color: '#10b981',
  },
  sellText: {
    color: '#ef4444',
  },
  emptyContainer: {
    alignItems: 'center',
    paddingVertical: 48,
  },
  emptyText: {
    color: '#64748b',
    marginTop: 16,
  },
});

