/**
 * Trades Screen
 */
import React, { useState } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  TouchableOpacity,
  RefreshControl,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';

interface Trade {
  id: string;
  pair: string;
  type: 'buy' | 'sell';
  volume: number;
  openPrice: number;
  profit: number;
  status: 'open' | 'closed';
}

export default function TradesScreen() {
  const [activeTab, setActiveTab] = useState<'open' | 'history'>('open');
  const [openTrades, setOpenTrades] = useState<Trade[]>([
    { id: '1', pair: 'EUR/USD', type: 'buy', volume: 0.1, openPrice: 1.0850, profit: 45.2, status: 'open' },
    { id: '2', pair: 'USD/JPY', type: 'sell', volume: 0.2, openPrice: 149.80, profit: -22.5, status: 'open' },
  ]);
  const [closedTrades, setClosedTrades] = useState<Trade[]>([
    { id: '3', pair: 'GBP/USD', type: 'buy', volume: 0.15, openPrice: 1.2600, profit: 120, status: 'closed' },
  ]);
  const [refreshing, setRefreshing] = useState(false);

  const trades = activeTab === 'open' ? openTrades : closedTrades;
  const totalProfit = openTrades.reduce((sum, t) => sum + t.profit, 0);

  const renderTrade = ({ item }: { item: Trade }) => (
    <View style={styles.tradeCard}>
      <View style={styles.tradeHeader}>
        <View style={styles.pairInfo}>
          <View style={[styles.typeIcon, item.type === 'buy' ? styles.buyIcon : styles.sellIcon]}>
            <Ionicons
              name={item.type === 'buy' ? 'trending-up' : 'trending-down'}
              size={16}
              color="#fff"
            />
          </View>
          <View>
            <Text style={styles.pairText}>{item.pair}</Text>
            <Text style={styles.volumeText}>{item.volume} lots</Text>
          </View>
        </View>
        <View style={styles.profitContainer}>
          <Text style={[styles.profitText, item.profit >= 0 ? styles.positive : styles.negative]}>
            {item.profit >= 0 ? '+' : ''}${item.profit.toFixed(2)}
          </Text>
        </View>
      </View>
      <View style={styles.tradeDetails}>
        <View style={styles.detailItem}>
          <Text style={styles.detailLabel}>Open</Text>
          <Text style={styles.detailValue}>{item.openPrice}</Text>
        </View>
        <View style={styles.detailItem}>
          <Text style={styles.detailLabel}>Type</Text>
          <Text style={[styles.detailValue, item.type === 'buy' ? styles.buyText : styles.sellText]}>
            {item.type.toUpperCase()}
          </Text>
        </View>
        {item.status === 'open' && (
          <TouchableOpacity style={styles.closeButton}>
            <Text style={styles.closeButtonText}>Close</Text>
          </TouchableOpacity>
        )}
      </View>
    </View>
  );

  return (
    <View style={styles.container}>
      {/* Summary */}
      <View style={styles.summaryCard}>
        <View style={styles.summaryItem}>
          <Text style={styles.summaryLabel}>Open Positions</Text>
          <Text style={styles.summaryValue}>{openTrades.length}</Text>
        </View>
        <View style={styles.summaryDivider} />
        <View style={styles.summaryItem}>
          <Text style={styles.summaryLabel}>Floating P&L</Text>
          <Text style={[styles.summaryValue, totalProfit >= 0 ? styles.positive : styles.negative]}>
            {totalProfit >= 0 ? '+' : ''}${totalProfit.toFixed(2)}
          </Text>
        </View>
      </View>

      {/* Tabs */}
      <View style={styles.tabs}>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'open' && styles.activeTab]}
          onPress={() => setActiveTab('open')}
        >
          <Text style={[styles.tabText, activeTab === 'open' && styles.activeTabText]}>
            Open ({openTrades.length})
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'history' && styles.activeTab]}
          onPress={() => setActiveTab('history')}
        >
          <Text style={[styles.tabText, activeTab === 'history' && styles.activeTabText]}>
            History
          </Text>
        </TouchableOpacity>
      </View>

      {/* Trades List */}
      <FlatList
        data={trades}
        renderItem={renderTrade}
        keyExtractor={(item) => item.id}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={() => {}} tintColor="#10b981" />
        }
        contentContainerStyle={styles.listContent}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="layers-outline" size={48} color="#64748b" />
            <Text style={styles.emptyText}>No trades</Text>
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
  summaryCard: {
    flexDirection: 'row',
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginBottom: 16,
  },
  summaryItem: {
    flex: 1,
    alignItems: 'center',
  },
  summaryDivider: {
    width: 1,
    backgroundColor: '#334155',
  },
  summaryLabel: {
    color: '#94a3b8',
    fontSize: 12,
  },
  summaryValue: {
    color: '#fff',
    fontSize: 24,
    fontWeight: 'bold',
    marginTop: 4,
  },
  tabs: {
    flexDirection: 'row',
    backgroundColor: '#1e293b',
    borderRadius: 12,
    padding: 4,
    marginBottom: 16,
  },
  tab: {
    flex: 1,
    paddingVertical: 12,
    alignItems: 'center',
    borderRadius: 8,
  },
  activeTab: {
    backgroundColor: '#334155',
  },
  tabText: {
    color: '#94a3b8',
    fontWeight: '500',
  },
  activeTabText: {
    color: '#fff',
  },
  listContent: {
    paddingBottom: 16,
  },
  tradeCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
  },
  tradeHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  pairInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  typeIcon: {
    width: 32,
    height: 32,
    borderRadius: 16,
    justifyContent: 'center',
    alignItems: 'center',
  },
  buyIcon: {
    backgroundColor: '#10b981',
  },
  sellIcon: {
    backgroundColor: '#ef4444',
  },
  pairText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  volumeText: {
    color: '#94a3b8',
    fontSize: 12,
  },
  profitContainer: {},
  profitText: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  positive: {
    color: '#10b981',
  },
  negative: {
    color: '#ef4444',
  },
  tradeDetails: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
    borderTopWidth: 1,
    borderTopColor: '#334155',
    paddingTop: 12,
  },
  detailItem: {},
  detailLabel: {
    color: '#94a3b8',
    fontSize: 10,
  },
  detailValue: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '500',
  },
  buyText: {
    color: '#10b981',
  },
  sellText: {
    color: '#ef4444',
  },
  closeButton: {
    marginLeft: 'auto',
    backgroundColor: '#ef4444',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
  },
  closeButtonText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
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

