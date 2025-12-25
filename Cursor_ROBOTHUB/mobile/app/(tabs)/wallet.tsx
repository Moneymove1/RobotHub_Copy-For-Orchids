/**
 * Wallet Screen - RobotTraderHub Mobile
 * Manage funds and view transactions
 */
import React, { useState, useRef, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  Animated,
  Modal,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../services/api';

interface Transaction {
  id: string;
  type: 'deposit' | 'withdrawal' | 'profit' | 'fee';
  amount: number;
  status: 'completed' | 'pending' | 'failed';
  date: string;
  description: string;
}

export default function WalletScreen() {
  const [refreshing, setRefreshing] = useState(false);
  const [showDepositModal, setShowDepositModal] = useState(false);
  const [showWithdrawModal, setShowWithdrawModal] = useState(false);
  
  const balanceAnim = useRef(new Animated.Value(0)).current;

  const { data: balance, refetch } = useQuery({
    queryKey: ['walletBalance'],
    queryFn: () => api.getWalletBalance(),
  });

  useEffect(() => {
    Animated.spring(balanceAnim, {
      toValue: 1,
      tension: 50,
      friction: 8,
      useNativeDriver: true,
    }).start();
  }, []);

  const onRefresh = async () => {
    setRefreshing(true);
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await refetch();
    setRefreshing(false);
  };

  // Mock data
  const mockBalance = {
    total: 15450.00,
    available: 12450.00,
    margin: 3000.00,
    profit: 2845.50,
  };

  const mockTransactions: Transaction[] = [
    { id: '1', type: 'profit', amount: 156.25, status: 'completed', date: 'Today, 10:30 AM', description: 'Trading profit' },
    { id: '2', type: 'deposit', amount: 1000.00, status: 'completed', date: 'Yesterday', description: 'Bank transfer' },
    { id: '3', type: 'fee', amount: -2.50, status: 'completed', date: 'Jan 13', description: 'Platform fee' },
    { id: '4', type: 'profit', amount: 89.00, status: 'completed', date: 'Jan 12', description: 'Trading profit' },
    { id: '5', type: 'withdrawal', amount: -500.00, status: 'pending', date: 'Jan 11', description: 'Bank withdrawal' },
  ];

  const getTransactionIcon = (type: Transaction['type']) => {
    switch (type) {
      case 'deposit': return { name: 'arrow-down-circle', color: '#10B981' };
      case 'withdrawal': return { name: 'arrow-up-circle', color: '#F59E0B' };
      case 'profit': return { name: 'trending-up', color: '#3B82F6' };
      case 'fee': return { name: 'remove-circle', color: '#EF4444' };
    }
  };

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
          <Text className="text-white text-2xl font-bold">Wallet</Text>
          <Text className="text-slate-400 mt-1">Manage your funds</Text>
        </View>

        {/* Balance Card */}
        <Animated.View
          style={{
            opacity: balanceAnim,
            transform: [{ scale: balanceAnim }],
          }}
          className="mx-6 mb-6"
        >
          <LinearGradient
            colors={['#10B981', '#059669']}
            start={{ x: 0, y: 0 }}
            end={{ x: 1, y: 1 }}
            className="rounded-3xl p-6"
          >
            <Text className="text-white/80 mb-1">Total Balance</Text>
            <Text className="text-white text-4xl font-bold mb-6">
              ${mockBalance.total.toLocaleString()}
            </Text>

            <View className="flex-row justify-between">
              <View>
                <Text className="text-white/60 text-sm">Available</Text>
                <Text className="text-white font-semibold">${mockBalance.available.toLocaleString()}</Text>
              </View>
              <View>
                <Text className="text-white/60 text-sm">In Margin</Text>
                <Text className="text-white font-semibold">${mockBalance.margin.toLocaleString()}</Text>
              </View>
              <View>
                <Text className="text-white/60 text-sm">Total Profit</Text>
                <Text className="text-white font-semibold">+${mockBalance.profit.toLocaleString()}</Text>
              </View>
            </View>
          </LinearGradient>
        </Animated.View>

        {/* Quick Actions */}
        <View className="flex-row px-6 gap-4 mb-8">
          <TouchableOpacity
            onPress={() => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
              setShowDepositModal(true);
            }}
            className="flex-1 bg-emerald-500/20 border border-emerald-500/30 rounded-2xl py-4 items-center"
          >
            <Ionicons name="arrow-down-circle" size={28} color="#10B981" />
            <Text className="text-emerald-400 font-semibold mt-2">Deposit</Text>
          </TouchableOpacity>
          
          <TouchableOpacity
            onPress={() => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
              setShowWithdrawModal(true);
            }}
            className="flex-1 bg-amber-500/20 border border-amber-500/30 rounded-2xl py-4 items-center"
          >
            <Ionicons name="arrow-up-circle" size={28} color="#F59E0B" />
            <Text className="text-amber-400 font-semibold mt-2">Withdraw</Text>
          </TouchableOpacity>
        </View>

        {/* Connected Accounts */}
        <View className="px-6 mb-8">
          <Text className="text-white font-semibold text-lg mb-4">Connected Accounts</Text>
          
          <View className="bg-slate-800/50 rounded-2xl border border-slate-700/50 overflow-hidden">
            {[
              { name: 'IC Markets', account: '****5678', balance: '$12,450.00', status: 'active' },
              { name: 'MetaMask', account: '0x1234...abcd', balance: '0.5 ETH', status: 'active' },
            ].map((account, index) => (
              <TouchableOpacity
                key={index}
                onPress={() => Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)}
                className={`flex-row items-center justify-between p-4 ${
                  index > 0 ? 'border-t border-slate-700/50' : ''
                }`}
              >
                <View className="flex-row items-center">
                  <View className="w-12 h-12 bg-slate-700 rounded-xl items-center justify-center mr-3">
                    <Ionicons 
                      name={account.name === 'MetaMask' ? 'wallet' : 'business'} 
                      size={24} 
                      color="#10B981" 
                    />
                  </View>
                  <View>
                    <Text className="text-white font-semibold">{account.name}</Text>
                    <Text className="text-slate-400 text-sm">{account.account}</Text>
                  </View>
                </View>
                <View className="items-end">
                  <Text className="text-white font-semibold">{account.balance}</Text>
                  <View className="flex-row items-center">
                    <View className="w-2 h-2 bg-emerald-500 rounded-full mr-1" />
                    <Text className="text-emerald-400 text-xs">Connected</Text>
                  </View>
                </View>
              </TouchableOpacity>
            ))}
          </View>
          
          <TouchableOpacity className="flex-row items-center justify-center py-4 mt-2">
            <Ionicons name="add-circle-outline" size={20} color="#10B981" />
            <Text className="text-emerald-400 font-semibold ml-2">Add Account</Text>
          </TouchableOpacity>
        </View>

        {/* Recent Transactions */}
        <View className="px-6">
          <View className="flex-row items-center justify-between mb-4">
            <Text className="text-white font-semibold text-lg">Recent Transactions</Text>
            <TouchableOpacity>
              <Text className="text-emerald-400">See All</Text>
            </TouchableOpacity>
          </View>
          
          <View className="bg-slate-800/50 rounded-2xl border border-slate-700/50 overflow-hidden">
            {mockTransactions.map((tx, index) => {
              const icon = getTransactionIcon(tx.type);
              const isPositive = tx.amount > 0;
              
              return (
                <View
                  key={tx.id}
                  className={`flex-row items-center justify-between p-4 ${
                    index > 0 ? 'border-t border-slate-700/50' : ''
                  }`}
                >
                  <View className="flex-row items-center">
                    <View 
                      className="w-10 h-10 rounded-xl items-center justify-center mr-3"
                      style={{ backgroundColor: icon.color + '20' }}
                    >
                      <Ionicons name={icon.name as any} size={20} color={icon.color} />
                    </View>
                    <View>
                      <Text className="text-white font-medium">{tx.description}</Text>
                      <Text className="text-slate-500 text-xs">{tx.date}</Text>
                    </View>
                  </View>
                  <View className="items-end">
                    <Text className={`font-semibold ${isPositive ? 'text-emerald-400' : 'text-slate-300'}`}>
                      {isPositive ? '+' : ''}{tx.amount.toFixed(2)} USD
                    </Text>
                    {tx.status === 'pending' && (
                      <View className="flex-row items-center">
                        <View className="w-2 h-2 bg-amber-500 rounded-full mr-1" />
                        <Text className="text-amber-400 text-xs">Pending</Text>
                      </View>
                    )}
                  </View>
                </View>
              );
            })}
          </View>
        </View>
      </ScrollView>

      {/* Deposit Modal */}
      <Modal
        visible={showDepositModal}
        animationType="slide"
        presentationStyle="pageSheet"
      >
        <View className="flex-1 bg-slate-900 p-6">
          <View className="flex-row items-center justify-between mb-8">
            <Text className="text-white text-2xl font-bold">Deposit Funds</Text>
            <TouchableOpacity onPress={() => setShowDepositModal(false)}>
              <Ionicons name="close" size={28} color="white" />
            </TouchableOpacity>
          </View>

          <Text className="text-slate-400 mb-6">Select deposit method</Text>

          {[
            { name: 'Bank Transfer', icon: 'business', fee: 'Free', time: '1-3 days' },
            { name: 'Credit Card', icon: 'card', fee: '2.5%', time: 'Instant' },
            { name: 'Crypto', icon: 'logo-bitcoin', fee: 'Network fee', time: '10-30 min' },
            { name: 'PayPal', icon: 'logo-paypal', fee: '1.5%', time: 'Instant' },
          ].map((method, index) => (
            <TouchableOpacity
              key={index}
              onPress={() => {
                Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
              }}
              className="flex-row items-center justify-between bg-slate-800 rounded-2xl p-4 mb-3"
            >
              <View className="flex-row items-center">
                <View className="w-12 h-12 bg-slate-700 rounded-xl items-center justify-center mr-4">
                  <Ionicons name={method.icon as any} size={24} color="#10B981" />
                </View>
                <View>
                  <Text className="text-white font-semibold">{method.name}</Text>
                  <Text className="text-slate-400 text-sm">Fee: {method.fee}</Text>
                </View>
              </View>
              <View className="items-end">
                <Text className="text-slate-400 text-sm">{method.time}</Text>
                <Ionicons name="chevron-forward" size={20} color="#64748B" />
              </View>
            </TouchableOpacity>
          ))}
        </View>
      </Modal>
    </View>
  );
}

