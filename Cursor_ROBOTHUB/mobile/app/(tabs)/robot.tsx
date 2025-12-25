/**
 * Robot Management Screen - RobotTraderHub Mobile
 * Control and configure trading robot
 */
import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  Alert,
  Animated,
  Switch,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../services/api';

interface RobotConfig {
  riskPerTrade: number;
  maxOpenTrades: number;
  useTrailingStop: boolean;
  trailingStart: number;
  stopLoss: number;
  takeProfit: number;
  symbols: string[];
  tradingHours: {
    start: number;
    end: number;
  };
  indicators: {
    rsi: boolean;
    ema: boolean;
    macd: boolean;
    bb: boolean;
  };
}

interface ParameterSliderProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  unit: string;
  onChange: (value: number) => void;
}

function ParameterSlider({ label, value, min, max, step, unit, onChange }: ParameterSliderProps) {
  return (
    <View className="mb-6">
      <View className="flex-row justify-between mb-2">
        <Text className="text-slate-400">{label}</Text>
        <Text className="text-white font-semibold">{value}{unit}</Text>
      </View>
      <View className="h-2 bg-slate-700 rounded-full overflow-hidden">
        <View
          className="h-full bg-emerald-500 rounded-full"
          style={{ width: `${((value - min) / (max - min)) * 100}%` }}
        />
      </View>
      <View className="flex-row justify-between mt-1">
        <TouchableOpacity
          onPress={() => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            onChange(Math.max(min, value - step));
          }}
          className="w-10 h-10 bg-slate-800 rounded-xl items-center justify-center"
        >
          <Ionicons name="remove" size={20} color="white" />
        </TouchableOpacity>
        <TouchableOpacity
          onPress={() => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            onChange(Math.min(max, value + step));
          }}
          className="w-10 h-10 bg-slate-800 rounded-xl items-center justify-center"
        >
          <Ionicons name="add" size={20} color="white" />
        </TouchableOpacity>
      </View>
    </View>
  );
}

export default function RobotScreen() {
  const queryClient = useQueryClient();
  const [refreshing, setRefreshing] = useState(false);
  const [activeTab, setActiveTab] = useState<'status' | 'config' | 'logs'>('status');
  
  const pulseAnim = useRef(new Animated.Value(1)).current;

  const { data: robotStatus, isLoading: statusLoading, refetch: refetchStatus } = useQuery({
    queryKey: ['robotStatus'],
    queryFn: () => api.getRobotStatus(),
  });

  const { data: robotConfig, isLoading: configLoading } = useQuery({
    queryKey: ['robotConfig'],
    queryFn: () => api.getRobotConfig(),
  });

  const [config, setConfig] = useState<RobotConfig>({
    riskPerTrade: 1.0,
    maxOpenTrades: 5,
    useTrailingStop: true,
    trailingStart: 30,
    stopLoss: 50,
    takeProfit: 100,
    symbols: ['EURUSD', 'GBPUSD', 'USDJPY'],
    tradingHours: { start: 8, end: 20 },
    indicators: {
      rsi: true,
      ema: false,
      macd: false,
      bb: false,
    },
  });

  useEffect(() => {
    if (robotConfig?.data) {
      setConfig(robotConfig.data);
    }
  }, [robotConfig]);

  // Pulse animation for active status
  useEffect(() => {
    const isActive = robotStatus?.data?.status === 'active';
    if (isActive) {
      Animated.loop(
        Animated.sequence([
          Animated.timing(pulseAnim, {
            toValue: 1.2,
            duration: 1000,
            useNativeDriver: true,
          }),
          Animated.timing(pulseAnim, {
            toValue: 1,
            duration: 1000,
            useNativeDriver: true,
          }),
        ])
      ).start();
    }
  }, [robotStatus]);

  const startMutation = useMutation({
    mutationFn: () => api.startRobot(),
    onSuccess: () => {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      queryClient.invalidateQueries({ queryKey: ['robotStatus'] });
    },
    onError: () => {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Error', 'Failed to start robot');
    },
  });

  const stopMutation = useMutation({
    mutationFn: () => api.stopRobot(),
    onSuccess: () => {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning);
      queryClient.invalidateQueries({ queryKey: ['robotStatus'] });
    },
    onError: () => {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Error', 'Failed to stop robot');
    },
  });

  const saveMutation = useMutation({
    mutationFn: (newConfig: RobotConfig) => api.updateRobotConfig(newConfig),
    onSuccess: () => {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      Alert.alert('Success', 'Configuration saved');
    },
    onError: () => {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Error', 'Failed to save configuration');
    },
  });

  const onRefresh = async () => {
    setRefreshing(true);
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await refetchStatus();
    setRefreshing(false);
  };

  const mockStatus = {
    status: 'active',
    uptime: '48h 23m',
    openTrades: 3,
    todayProfit: 156.25,
    todayTrades: 12,
    lastTrade: '2 min ago',
  };

  const handleToggleRobot = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    
    if (mockStatus.status === 'active') {
      Alert.alert(
        'Stop Robot',
        'Are you sure you want to stop the trading robot?',
        [
          { text: 'Cancel', style: 'cancel' },
          { 
            text: 'Stop', 
            style: 'destructive',
            onPress: () => stopMutation.mutate(),
          },
        ]
      );
    } else {
      startMutation.mutate();
    }
  };

  const renderStatusTab = () => (
    <View>
      {/* Main Status Card */}
      <View className="bg-slate-800/50 rounded-2xl p-6 border border-slate-700/50 mb-6">
        <View className="items-center mb-6">
          <Animated.View
            style={{ transform: [{ scale: pulseAnim }] }}
            className="w-24 h-24 rounded-full items-center justify-center mb-4"
          >
            <LinearGradient
              colors={mockStatus.status === 'active' ? ['#10B981', '#059669'] : ['#64748B', '#475569']}
              className="w-full h-full rounded-full items-center justify-center"
            >
              <Ionicons name="hardware-chip" size={40} color="white" />
            </LinearGradient>
          </Animated.View>
          
          <Text className="text-white text-2xl font-bold mb-1">
            Robot {mockStatus.status === 'active' ? 'Active' : 'Stopped'}
          </Text>
          <Text className="text-slate-400">
            {mockStatus.status === 'active' ? `Running for ${mockStatus.uptime}` : 'Ready to start'}
          </Text>
        </View>

        <TouchableOpacity onPress={handleToggleRobot}>
          <LinearGradient
            colors={mockStatus.status === 'active' ? ['#EF4444', '#DC2626'] : ['#10B981', '#059669']}
            className="py-4 rounded-xl items-center"
          >
            <View className="flex-row items-center">
              <Ionicons 
                name={mockStatus.status === 'active' ? 'stop-circle' : 'play-circle'} 
                size={24} 
                color="white" 
              />
              <Text className="text-white font-semibold text-lg ml-2">
                {mockStatus.status === 'active' ? 'Stop Robot' : 'Start Robot'}
              </Text>
            </View>
          </LinearGradient>
        </TouchableOpacity>
      </View>

      {/* Stats Grid */}
      <View className="flex-row flex-wrap justify-between mb-6">
        {[
          { label: 'Open Trades', value: mockStatus.openTrades.toString(), icon: 'swap-horizontal' },
          { label: "Today's Profit", value: `$${mockStatus.todayProfit}`, icon: 'trending-up' },
          { label: "Today's Trades", value: mockStatus.todayTrades.toString(), icon: 'bar-chart' },
          { label: 'Last Trade', value: mockStatus.lastTrade, icon: 'time' },
        ].map((stat) => (
          <View 
            key={stat.label}
            className="w-[48%] bg-slate-800/50 rounded-2xl p-4 border border-slate-700/50 mb-4"
          >
            <View className="w-10 h-10 bg-emerald-500/20 rounded-xl items-center justify-center mb-2">
              <Ionicons name={stat.icon as any} size={20} color="#10B981" />
            </View>
            <Text className="text-slate-400 text-sm">{stat.label}</Text>
            <Text className="text-white font-bold text-lg">{stat.value}</Text>
          </View>
        ))}
      </View>
    </View>
  );

  const renderConfigTab = () => (
    <View>
      {/* Risk Management */}
      <View className="bg-slate-800/50 rounded-2xl p-5 border border-slate-700/50 mb-6">
        <Text className="text-white font-semibold text-lg mb-4">Risk Management</Text>
        
        <ParameterSlider
          label="Risk Per Trade"
          value={config.riskPerTrade}
          min={0.1}
          max={5}
          step={0.1}
          unit="%"
          onChange={(v) => setConfig({ ...config, riskPerTrade: v })}
        />
        
        <ParameterSlider
          label="Max Open Trades"
          value={config.maxOpenTrades}
          min={1}
          max={10}
          step={1}
          unit=""
          onChange={(v) => setConfig({ ...config, maxOpenTrades: v })}
        />

        <ParameterSlider
          label="Stop Loss"
          value={config.stopLoss}
          min={10}
          max={200}
          step={5}
          unit=" pips"
          onChange={(v) => setConfig({ ...config, stopLoss: v })}
        />

        <ParameterSlider
          label="Take Profit"
          value={config.takeProfit}
          min={20}
          max={500}
          step={10}
          unit=" pips"
          onChange={(v) => setConfig({ ...config, takeProfit: v })}
        />
      </View>

      {/* Trailing Stop */}
      <View className="bg-slate-800/50 rounded-2xl p-5 border border-slate-700/50 mb-6">
        <View className="flex-row items-center justify-between mb-4">
          <Text className="text-white font-semibold text-lg">Trailing Stop</Text>
          <Switch
            value={config.useTrailingStop}
            onValueChange={(v) => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
              setConfig({ ...config, useTrailingStop: v });
            }}
            trackColor={{ false: '#475569', true: '#10B981' }}
            thumbColor="white"
          />
        </View>
        
        {config.useTrailingStop && (
          <ParameterSlider
            label="Trailing Start"
            value={config.trailingStart}
            min={10}
            max={100}
            step={5}
            unit=" pips"
            onChange={(v) => setConfig({ ...config, trailingStart: v })}
          />
        )}
      </View>

      {/* Indicators */}
      <View className="bg-slate-800/50 rounded-2xl p-5 border border-slate-700/50 mb-6">
        <Text className="text-white font-semibold text-lg mb-4">Indicators</Text>
        
        {Object.entries(config.indicators).map(([key, value]) => (
          <View key={key} className="flex-row items-center justify-between py-3 border-b border-slate-700/50">
            <View className="flex-row items-center">
              <View className="w-10 h-10 bg-slate-700 rounded-xl items-center justify-center mr-3">
                <Ionicons name="analytics" size={20} color="#10B981" />
              </View>
              <Text className="text-white font-medium">{key.toUpperCase()}</Text>
            </View>
            <Switch
              value={value}
              onValueChange={(v) => {
                Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                setConfig({
                  ...config,
                  indicators: { ...config.indicators, [key]: v },
                });
              }}
              trackColor={{ false: '#475569', true: '#10B981' }}
              thumbColor="white"
            />
          </View>
        ))}
      </View>

      {/* Save Button */}
      <TouchableOpacity 
        onPress={() => saveMutation.mutate(config)}
        className="mb-8"
      >
        <LinearGradient
          colors={['#10B981', '#059669']}
          className="py-4 rounded-xl items-center"
        >
          <Text className="text-white font-semibold text-lg">Save Configuration</Text>
        </LinearGradient>
      </TouchableOpacity>
    </View>
  );

  const renderLogsTab = () => (
    <View className="bg-slate-800/50 rounded-2xl p-4 border border-slate-700/50">
      <Text className="text-white font-semibold mb-4">Recent Activity</Text>
      
      {[
        { time: '10:30:15', type: 'trade', message: 'Opened BUY EURUSD @ 1.0856', status: 'success' },
        { time: '10:28:42', type: 'signal', message: 'RSI oversold signal detected', status: 'info' },
        { time: '10:25:00', type: 'trade', message: 'Closed SELL GBPUSD +$45.30', status: 'success' },
        { time: '10:20:15', type: 'system', message: 'Configuration updated', status: 'info' },
        { time: '10:15:00', type: 'error', message: 'Connection timeout, retrying...', status: 'warning' },
      ].map((log, index) => (
        <View 
          key={index}
          className="flex-row items-start py-3 border-b border-slate-700/50"
        >
          <Text className="text-slate-500 text-xs w-16">{log.time}</Text>
          <View className={`w-2 h-2 rounded-full mt-1 mr-2 ${
            log.status === 'success' ? 'bg-emerald-500' :
            log.status === 'warning' ? 'bg-amber-500' : 'bg-blue-500'
          }`} />
          <Text className="text-slate-300 flex-1 text-sm">{log.message}</Text>
        </View>
      ))}
    </View>
  );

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
          <Text className="text-white text-2xl font-bold">Trading Robot</Text>
          <Text className="text-slate-400 mt-1">Manage your automated trading</Text>
        </View>

        {/* Tab Navigation */}
        <View className="flex-row mx-6 mb-6 bg-slate-800/50 rounded-xl p-1">
          {(['status', 'config', 'logs'] as const).map((tab) => (
            <TouchableOpacity
              key={tab}
              onPress={() => {
                Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                setActiveTab(tab);
              }}
              className={`flex-1 py-3 rounded-lg ${activeTab === tab ? 'bg-emerald-500' : ''}`}
            >
              <Text className={`text-center font-semibold capitalize ${
                activeTab === tab ? 'text-white' : 'text-slate-400'
              }`}>
                {tab}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Tab Content */}
        <View className="px-6">
          {activeTab === 'status' && renderStatusTab()}
          {activeTab === 'config' && renderConfigTab()}
          {activeTab === 'logs' && renderLogsTab()}
        </View>
      </ScrollView>
    </View>
  );
}

