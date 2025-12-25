/**
 * Dashboard Screen - RobotTraderHub Mobile
 * Main dashboard with trading overview and quick actions
 */
import React, { useRef, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  Animated,
  Dimensions,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../services/api';

const { width } = Dimensions.get('window');

interface StatCardProps {
  title: string;
  value: string;
  change: string;
  isPositive: boolean;
  icon: keyof typeof Ionicons.glyphMap;
  delay: number;
}

function StatCard({ title, value, change, isPositive, icon, delay }: StatCardProps) {
  const fadeAnim = useRef(new Animated.Value(0)).current;
  const slideAnim = useRef(new Animated.Value(20)).current;

  useEffect(() => {
    Animated.parallel([
      Animated.timing(fadeAnim, {
        toValue: 1,
        duration: 400,
        delay,
        useNativeDriver: true,
      }),
      Animated.spring(slideAnim, {
        toValue: 0,
        tension: 50,
        friction: 8,
        delay,
        useNativeDriver: true,
      }),
    ]).start();
  }, []);

  return (
    <Animated.View
      style={{
        opacity: fadeAnim,
        transform: [{ translateY: slideAnim }],
      }}
      className="bg-slate-800/50 rounded-2xl p-4 border border-slate-700/50"
    >
      <View className="flex-row items-center justify-between mb-2">
        <View className="w-10 h-10 bg-slate-700/50 rounded-xl items-center justify-center">
          <Ionicons name={icon} size={20} color="#10B981" />
        </View>
        <View className={`px-2 py-1 rounded-full ${isPositive ? 'bg-emerald-500/20' : 'bg-red-500/20'}`}>
          <Text className={`text-xs font-semibold ${isPositive ? 'text-emerald-400' : 'text-red-400'}`}>
            {change}
          </Text>
        </View>
      </View>
      <Text className="text-slate-400 text-sm">{title}</Text>
      <Text className="text-white text-xl font-bold mt-1">{value}</Text>
    </Animated.View>
  );
}

interface QuickActionProps {
  icon: keyof typeof Ionicons.glyphMap;
  label: string;
  color: string;
  onPress: () => void;
}

function QuickAction({ icon, label, color, onPress }: QuickActionProps) {
  return (
    <TouchableOpacity
      onPress={() => {
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
        onPress();
      }}
      className="items-center"
    >
      <View 
        className="w-14 h-14 rounded-2xl items-center justify-center mb-2"
        style={{ backgroundColor: color + '20' }}
      >
        <Ionicons name={icon} size={24} color={color} />
      </View>
      <Text className="text-slate-400 text-xs">{label}</Text>
    </TouchableOpacity>
  );
}

interface TradeItemProps {
  symbol: string;
  type: 'buy' | 'sell';
  profit: number;
  time: string;
}

function TradeItem({ symbol, type, profit, time }: TradeItemProps) {
  const isProfit = profit > 0;
  
  return (
    <View className="flex-row items-center justify-between py-3 border-b border-slate-700/50">
      <View className="flex-row items-center">
        <View className={`w-10 h-10 rounded-xl items-center justify-center ${
          type === 'buy' ? 'bg-emerald-500/20' : 'bg-red-500/20'
        }`}>
          <Ionicons 
            name={type === 'buy' ? 'trending-up' : 'trending-down'} 
            size={18} 
            color={type === 'buy' ? '#10B981' : '#EF4444'} 
          />
        </View>
        <View className="ml-3">
          <Text className="text-white font-semibold">{symbol}</Text>
          <Text className="text-slate-400 text-xs capitalize">{type}</Text>
        </View>
      </View>
      <View className="items-end">
        <Text className={`font-semibold ${isProfit ? 'text-emerald-400' : 'text-red-400'}`}>
          {isProfit ? '+' : ''}{profit.toFixed(2)} USD
        </Text>
        <Text className="text-slate-500 text-xs">{time}</Text>
      </View>
    </View>
  );
}

export default function DashboardScreen() {
  const router = useRouter();
  
  const { data: dashboardData, isLoading, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => api.getDashboard(),
  });

  const [refreshing, setRefreshing] = React.useState(false);

  const onRefresh = async () => {
    setRefreshing(true);
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await refetch();
    setRefreshing(false);
  };

  const mockData = {
    balance: 12450.00,
    equity: 13250.75,
    profit: 2845.50,
    todayProfit: 156.25,
    robotStatus: 'active',
    recentTrades: [
      { symbol: 'EURUSD', type: 'buy' as const, profit: 45.30, time: '10:30 AM' },
      { symbol: 'GBPUSD', type: 'sell' as const, profit: -12.50, time: '09:45 AM' },
      { symbol: 'USDJPY', type: 'buy' as const, profit: 28.75, time: '08:20 AM' },
      { symbol: 'XAUUSD', type: 'buy' as const, profit: 156.00, time: '07:15 AM' },
    ],
  };

  const stats = [
    { title: 'Total Balance', value: `$${mockData.balance.toLocaleString()}`, change: '+12.5%', isPositive: true, icon: 'wallet' as const },
    { title: 'Equity', value: `$${mockData.equity.toLocaleString()}`, change: '+8.2%', isPositive: true, icon: 'stats-chart' as const },
    { title: 'Total Profit', value: `$${mockData.profit.toLocaleString()}`, change: '+22.8%', isPositive: true, icon: 'trending-up' as const },
    { title: "Today's P/L", value: `$${mockData.todayProfit.toLocaleString()}`, change: '+2.3%', isPositive: true, icon: 'today' as const },
  ];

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
      >
        {/* Header */}
        <LinearGradient
          colors={['#10B981', '#059669']}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          className="pt-16 pb-8 px-6 rounded-b-3xl"
        >
          <View className="flex-row items-center justify-between mb-6">
            <View>
              <Text className="text-white/80 text-sm">Welcome back,</Text>
              <Text className="text-white text-2xl font-bold">Trader</Text>
            </View>
            <TouchableOpacity 
              onPress={() => router.push('/notifications')}
              className="w-10 h-10 bg-white/20 rounded-xl items-center justify-center"
            >
              <Ionicons name="notifications-outline" size={22} color="white" />
              <View className="absolute -top-1 -right-1 w-4 h-4 bg-red-500 rounded-full items-center justify-center">
                <Text className="text-white text-xs">3</Text>
              </View>
            </TouchableOpacity>
          </View>

          {/* Robot Status Card */}
          <View className="bg-white/10 rounded-2xl p-4 backdrop-blur">
            <View className="flex-row items-center justify-between">
              <View className="flex-row items-center">
                <View className="w-12 h-12 bg-white/20 rounded-xl items-center justify-center">
                  <Ionicons name="hardware-chip" size={24} color="white" />
                </View>
                <View className="ml-3">
                  <Text className="text-white font-semibold text-lg">Trading Robot</Text>
                  <View className="flex-row items-center mt-1">
                    <View className="w-2 h-2 bg-green-400 rounded-full mr-2" />
                    <Text className="text-white/80 text-sm">Active • Running 24/7</Text>
                  </View>
                </View>
              </View>
              <TouchableOpacity 
                onPress={() => {
                  Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
                  router.push('/robot');
                }}
                className="bg-white/20 px-4 py-2 rounded-xl"
              >
                <Text className="text-white font-semibold">Manage</Text>
              </TouchableOpacity>
            </View>
          </View>
        </LinearGradient>

        <View className="px-6 -mt-4">
          {/* Stats Grid */}
          <View className="flex-row flex-wrap justify-between">
            {stats.map((stat, index) => (
              <View key={stat.title} className="w-[48%] mb-4">
                <StatCard {...stat} delay={index * 100} />
              </View>
            ))}
          </View>

          {/* Quick Actions */}
          <View className="mt-6 mb-4">
            <Text className="text-white text-lg font-semibold mb-4">Quick Actions</Text>
            <View className="flex-row justify-around bg-slate-800/50 rounded-2xl p-4 border border-slate-700/50">
              <QuickAction 
                icon="play-circle" 
                label="Start Robot" 
                color="#10B981"
                onPress={() => router.push('/robot')}
              />
              <QuickAction 
                icon="pulse" 
                label="Signals" 
                color="#3B82F6"
                onPress={() => router.push('/signals')}
              />
              <QuickAction 
                icon="analytics" 
                label="Analytics" 
                color="#8B5CF6"
                onPress={() => router.push('/analytics')}
              />
              <QuickAction 
                icon="card" 
                label="Deposit" 
                color="#F59E0B"
                onPress={() => router.push('/wallet')}
              />
            </View>
          </View>

          {/* Recent Trades */}
          <View className="mt-4 mb-32">
            <View className="flex-row items-center justify-between mb-4">
              <Text className="text-white text-lg font-semibold">Recent Trades</Text>
              <TouchableOpacity onPress={() => router.push('/trades')}>
                <Text className="text-emerald-400">See All</Text>
              </TouchableOpacity>
            </View>
            <View className="bg-slate-800/50 rounded-2xl p-4 border border-slate-700/50">
              {mockData.recentTrades.map((trade, index) => (
                <TradeItem key={index} {...trade} />
              ))}
            </View>
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

