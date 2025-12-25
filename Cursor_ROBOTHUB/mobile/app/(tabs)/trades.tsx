/**
 * Trades Screen - RobotTraderHub Mobile
 * View and manage trading positions
 */
import React, { useState, useRef, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  Animated,
  FlatList,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../services/api';

interface Trade {
  id: string;
  symbol: string;
  type: 'buy' | 'sell';
  volume: number;
  openPrice: number;
  currentPrice: number;
  profit: number;
  stopLoss: number;
  takeProfit: number;
  openTime: string;
  status: 'open' | 'closed';
}

interface TradeCardProps {
  trade: Trade;
  index: number;
}

function TradeCard({ trade, index }: TradeCardProps) {
  const fadeAnim = useRef(new Animated.Value(0)).current;
  const slideAnim = useRef(new Animated.Value(30)).current;
  
  const isProfit = trade.profit > 0;
  const profitPercent = ((trade.currentPrice - trade.openPrice) / trade.openPrice * 100 * (trade.type === 'buy' ? 1 : -1)).toFixed(2);

  useEffect(() => {
    Animated.parallel([
      Animated.timing(fadeAnim, {
        toValue: 1,
        duration: 300,
        delay: index * 50,
        useNativeDriver: true,
      }),
      Animated.spring(slideAnim, {
        toValue: 0,
        tension: 50,
        friction: 10,
        delay: index * 50,
        useNativeDriver: true,
      }),
    ]).start();
  }, []);

  return (
    <Animated.View
      style={{
        opacity: fadeAnim,
        transform: [{ translateX: slideAnim }],
      }}
    >
      <TouchableOpacity
        onPress={() => Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)}
        className="bg-slate-800/50 rounded-2xl p-4 border border-slate-700/50 mb-3"
        style={{
          borderLeftWidth: 4,
          borderLeftColor: trade.type === 'buy' ? '#10B981' : '#EF4444',
        }}
      >
        {/* Header */}
        <View className="flex-row items-center justify-between mb-3">
          <View className="flex-row items-center">
            <View className={`w-10 h-10 rounded-xl items-center justify-center mr-3 ${
              trade.type === 'buy' ? 'bg-emerald-500/20' : 'bg-red-500/20'
            }`}>
              <Ionicons
                name={trade.type === 'buy' ? 'trending-up' : 'trending-down'}
                size={20}
                color={trade.type === 'buy' ? '#10B981' : '#EF4444'}
              />
            </View>
            <View>
              <Text className="text-white font-bold text-lg">{trade.symbol}</Text>
              <View className="flex-row items-center">
                <View className={`px-2 py-0.5 rounded ${
                  trade.type === 'buy' ? 'bg-emerald-500/20' : 'bg-red-500/20'
                }`}>
                  <Text className={`text-xs font-semibold uppercase ${
                    trade.type === 'buy' ? 'text-emerald-400' : 'text-red-400'
                  }`}>
                    {trade.type}
                  </Text>
                </View>
                <Text className="text-slate-400 text-xs ml-2">{trade.volume} lots</Text>
              </View>
            </View>
          </View>
          
          <View className="items-end">
            <Text className={`font-bold text-lg ${isProfit ? 'text-emerald-400' : 'text-red-400'}`}>
              {isProfit ? '+' : ''}{trade.profit.toFixed(2)}
            </Text>
            <Text className={`text-xs ${isProfit ? 'text-emerald-400' : 'text-red-400'}`}>
              {isProfit ? '+' : ''}{profitPercent}%
            </Text>
          </View>
        </View>

        {/* Price Info */}
        <View className="flex-row justify-between bg-slate-900/50 rounded-xl p-3">
          <View>
            <Text className="text-slate-500 text-xs">Open Price</Text>
            <Text className="text-white font-semibold">{trade.openPrice}</Text>
          </View>
          <View className="items-center">
            <Text className="text-slate-500 text-xs">Current</Text>
            <Text className="text-white font-semibold">{trade.currentPrice}</Text>
          </View>
          <View className="items-end">
            <Text className="text-slate-500 text-xs">SL / TP</Text>
            <Text className="text-slate-400 font-semibold">
              {trade.stopLoss} / {trade.takeProfit}
            </Text>
          </View>
        </View>
      </TouchableOpacity>
    </Animated.View>
  );
}

export default function TradesScreen() {
  const [activeFilter, setActiveFilter] = useState<'open' | 'closed'>('open');
  const [refreshing, setRefreshing] = useState(false);

  const { data: trades, isLoading, refetch } = useQuery({
    queryKey: ['trades', activeFilter],
    queryFn: () => api.getTrades({ status: activeFilter }),
  });

  const onRefresh = async () => {
    setRefreshing(true);
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await refetch();
    setRefreshing(false);
  };

  // Mock data
  const mockTrades: Trade[] = [
    {
      id: '1',
      symbol: 'EURUSD',
      type: 'buy',
      volume: 0.5,
      openPrice: 1.0856,
      currentPrice: 1.0892,
      profit: 180.00,
      stopLoss: 1.0800,
      takeProfit: 1.0950,
      openTime: '2024-01-15 10:30',
      status: 'open',
    },
    {
      id: '2',
      symbol: 'GBPUSD',
      type: 'sell',
      volume: 0.3,
      openPrice: 1.2720,
      currentPrice: 1.2705,
      profit: 45.00,
      stopLoss: 1.2780,
      takeProfit: 1.2650,
      openTime: '2024-01-15 09:45',
      status: 'open',
    },
    {
      id: '3',
      symbol: 'USDJPY',
      type: 'buy',
      volume: 0.2,
      openPrice: 148.50,
      currentPrice: 148.35,
      profit: -30.00,
      stopLoss: 148.00,
      takeProfit: 149.50,
      openTime: '2024-01-15 08:20',
      status: 'open',
    },
    {
      id: '4',
      symbol: 'XAUUSD',
      type: 'buy',
      volume: 0.1,
      openPrice: 2025.00,
      currentPrice: 2038.50,
      profit: 135.00,
      stopLoss: 2015.00,
      takeProfit: 2050.00,
      openTime: '2024-01-14 22:00',
      status: 'open',
    },
  ];

  const openTrades = mockTrades.filter(t => t.status === 'open');
  const closedTrades = mockTrades.filter(t => t.status === 'closed');
  const displayTrades = activeFilter === 'open' ? openTrades : closedTrades;

  const totalProfit = openTrades.reduce((sum, t) => sum + t.profit, 0);

  return (
    <View className="flex-1 bg-slate-900">
      <ScrollView
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor="#10B981"
          />
        }
        contentContainerStyle={{ paddingBottom: 100 }}
      >
        {/* Header */}
        <View className="pt-16 pb-6 px-6">
          <Text className="text-white text-2xl font-bold">Trades</Text>
          <Text className="text-slate-400 mt-1">Monitor your positions</Text>
        </View>

        {/* Summary Card */}
        <View className="mx-6 bg-slate-800/50 rounded-2xl p-5 border border-slate-700/50 mb-6">
          <View className="flex-row justify-between items-center mb-4">
            <Text className="text-slate-400">Open Positions</Text>
            <View className="flex-row items-center">
              <View className="w-2 h-2 bg-emerald-500 rounded-full mr-2" />
              <Text className="text-white font-semibold">{openTrades.length} trades</Text>
            </View>
          </View>
          
          <View className="flex-row justify-between">
            <View>
              <Text className="text-slate-500 text-sm">Total P/L</Text>
              <Text className={`text-2xl font-bold ${totalProfit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                {totalProfit >= 0 ? '+' : ''}{totalProfit.toFixed(2)} USD
              </Text>
            </View>
            <View className="items-end">
              <Text className="text-slate-500 text-sm">Total Volume</Text>
              <Text className="text-white text-lg font-semibold">
                {openTrades.reduce((sum, t) => sum + t.volume, 0).toFixed(2)} lots
              </Text>
            </View>
          </View>
        </View>

        {/* Filter Tabs */}
        <View className="flex-row mx-6 mb-6 bg-slate-800/50 rounded-xl p-1">
          {(['open', 'closed'] as const).map((filter) => (
            <TouchableOpacity
              key={filter}
              onPress={() => {
                Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                setActiveFilter(filter);
              }}
              className={`flex-1 py-3 rounded-lg ${activeFilter === filter ? 'bg-emerald-500' : ''}`}
            >
              <Text className={`text-center font-semibold capitalize ${
                activeFilter === filter ? 'text-white' : 'text-slate-400'
              }`}>
                {filter} ({filter === 'open' ? openTrades.length : closedTrades.length})
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Trades List */}
        <View className="px-6">
          {displayTrades.length > 0 ? (
            displayTrades.map((trade, index) => (
              <TradeCard key={trade.id} trade={trade} index={index} />
            ))
          ) : (
            <View className="items-center py-12">
              <Ionicons name="swap-horizontal-outline" size={48} color="#64748B" />
              <Text className="text-slate-400 mt-4">
                No {activeFilter} trades
              </Text>
            </View>
          )}
        </View>
      </ScrollView>
    </View>
  );
}

