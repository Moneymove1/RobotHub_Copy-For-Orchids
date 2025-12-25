/**
 * Profile Screen - RobotTraderHub Mobile
 * User profile and settings management
 */
import React, { useState } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  Image,
  Alert,
  Switch,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { useAuthStore } from '../../stores/authStore';

interface MenuItemProps {
  icon: keyof typeof Ionicons.glyphMap;
  label: string;
  value?: string;
  onPress?: () => void;
  isSwitch?: boolean;
  switchValue?: boolean;
  onSwitchChange?: (value: boolean) => void;
  showChevron?: boolean;
  danger?: boolean;
}

function MenuItem({ 
  icon, 
  label, 
  value, 
  onPress, 
  isSwitch, 
  switchValue, 
  onSwitchChange,
  showChevron = true,
  danger = false,
}: MenuItemProps) {
  return (
    <TouchableOpacity
      onPress={() => {
        if (onPress) {
          Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
          onPress();
        }
      }}
      disabled={isSwitch}
      className="flex-row items-center justify-between py-4 border-b border-slate-700/50"
    >
      <View className="flex-row items-center">
        <View className={`w-10 h-10 rounded-xl items-center justify-center mr-4 ${
          danger ? 'bg-red-500/20' : 'bg-slate-700'
        }`}>
          <Ionicons name={icon} size={20} color={danger ? '#EF4444' : '#10B981'} />
        </View>
        <Text className={`font-medium ${danger ? 'text-red-400' : 'text-white'}`}>
          {label}
        </Text>
      </View>
      
      {isSwitch ? (
        <Switch
          value={switchValue}
          onValueChange={(v) => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            onSwitchChange?.(v);
          }}
          trackColor={{ false: '#475569', true: '#10B981' }}
          thumbColor="white"
        />
      ) : (
        <View className="flex-row items-center">
          {value && <Text className="text-slate-400 mr-2">{value}</Text>}
          {showChevron && <Ionicons name="chevron-forward" size={20} color="#64748B" />}
        </View>
      )}
    </TouchableOpacity>
  );
}

export default function ProfileScreen() {
  const router = useRouter();
  const { user, logout } = useAuthStore();
  
  const [notifications, setNotifications] = useState(true);
  const [biometrics, setBiometrics] = useState(true);
  const [darkMode, setDarkMode] = useState(true);

  const handleLogout = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    
    Alert.alert(
      'Sign Out',
      'Are you sure you want to sign out?',
      [
        { text: 'Cancel', style: 'cancel' },
        { 
          text: 'Sign Out', 
          style: 'destructive',
          onPress: async () => {
            await logout();
            router.replace('/(auth)/login');
          },
        },
      ]
    );
  };

  // Mock user data
  const mockUser = {
    firstName: 'John',
    lastName: 'Doe',
    email: 'john.doe@example.com',
    phone: '+1 (555) 123-4567',
    avatar: null,
    memberSince: 'Jan 2024',
    plan: 'Premium',
    isVerified: true,
  };

  return (
    <View className="flex-1 bg-slate-900">
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={{ paddingBottom: 100 }}
      >
        {/* Header */}
        <LinearGradient
          colors={['#10B981', '#059669']}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          className="pt-16 pb-24 px-6"
        >
          <Text className="text-white text-2xl font-bold">Profile</Text>
        </LinearGradient>

        {/* Profile Card */}
        <View className="mx-6 -mt-16 bg-slate-800 rounded-3xl p-6 border border-slate-700/50">
          <View className="items-center mb-4">
            {mockUser.avatar ? (
              <Image 
                source={{ uri: mockUser.avatar }} 
                className="w-24 h-24 rounded-full"
              />
            ) : (
              <View className="w-24 h-24 bg-emerald-500 rounded-full items-center justify-center">
                <Text className="text-white text-3xl font-bold">
                  {mockUser.firstName[0]}{mockUser.lastName[0]}
                </Text>
              </View>
            )}
            
            {mockUser.isVerified && (
              <View className="absolute bottom-0 right-1/2 transform translate-x-8 bg-emerald-500 rounded-full p-1">
                <Ionicons name="checkmark" size={16} color="white" />
              </View>
            )}
          </View>
          
          <Text className="text-white text-xl font-bold text-center">
            {mockUser.firstName} {mockUser.lastName}
          </Text>
          <Text className="text-slate-400 text-center mt-1">{mockUser.email}</Text>
          
          <View className="flex-row justify-center mt-4">
            <View className="bg-emerald-500/20 px-4 py-2 rounded-full">
              <Text className="text-emerald-400 font-semibold">{mockUser.plan} Member</Text>
            </View>
          </View>
          
          <View className="flex-row justify-around mt-6 pt-6 border-t border-slate-700">
            <View className="items-center">
              <Text className="text-white font-bold text-lg">$15,450</Text>
              <Text className="text-slate-400 text-sm">Balance</Text>
            </View>
            <View className="items-center">
              <Text className="text-emerald-400 font-bold text-lg">+$2,845</Text>
              <Text className="text-slate-400 text-sm">Profit</Text>
            </View>
            <View className="items-center">
              <Text className="text-white font-bold text-lg">156</Text>
              <Text className="text-slate-400 text-sm">Trades</Text>
            </View>
          </View>
        </View>

        {/* Account Section */}
        <View className="mx-6 mt-8">
          <Text className="text-slate-400 text-sm font-semibold mb-4">ACCOUNT</Text>
          <View className="bg-slate-800/50 rounded-2xl px-4">
            <MenuItem
              icon="person-outline"
              label="Edit Profile"
              onPress={() => router.push('/profile/edit')}
            />
            <MenuItem
              icon="shield-checkmark-outline"
              label="Verification"
              value={mockUser.isVerified ? 'Verified' : 'Pending'}
              onPress={() => router.push('/profile/verification')}
            />
            <MenuItem
              icon="card-outline"
              label="Subscription"
              value={mockUser.plan}
              onPress={() => router.push('/subscription')}
            />
            <MenuItem
              icon="key-outline"
              label="Change Password"
              onPress={() => router.push('/profile/password')}
              showChevron
            />
          </View>
        </View>

        {/* Security Section */}
        <View className="mx-6 mt-8">
          <Text className="text-slate-400 text-sm font-semibold mb-4">SECURITY</Text>
          <View className="bg-slate-800/50 rounded-2xl px-4">
            <MenuItem
              icon="finger-print"
              label="Biometric Login"
              isSwitch
              switchValue={biometrics}
              onSwitchChange={setBiometrics}
            />
            <MenuItem
              icon="lock-closed-outline"
              label="Two-Factor Auth"
              value="Enabled"
              onPress={() => router.push('/profile/2fa')}
            />
            <MenuItem
              icon="phone-portrait-outline"
              label="Active Sessions"
              onPress={() => router.push('/profile/sessions')}
            />
          </View>
        </View>

        {/* Preferences Section */}
        <View className="mx-6 mt-8">
          <Text className="text-slate-400 text-sm font-semibold mb-4">PREFERENCES</Text>
          <View className="bg-slate-800/50 rounded-2xl px-4">
            <MenuItem
              icon="notifications-outline"
              label="Push Notifications"
              isSwitch
              switchValue={notifications}
              onSwitchChange={setNotifications}
            />
            <MenuItem
              icon="moon-outline"
              label="Dark Mode"
              isSwitch
              switchValue={darkMode}
              onSwitchChange={setDarkMode}
            />
            <MenuItem
              icon="language-outline"
              label="Language"
              value="English"
              onPress={() => router.push('/profile/language')}
            />
            <MenuItem
              icon="cash-outline"
              label="Currency"
              value="USD"
              onPress={() => router.push('/profile/currency')}
            />
          </View>
        </View>

        {/* Support Section */}
        <View className="mx-6 mt-8">
          <Text className="text-slate-400 text-sm font-semibold mb-4">SUPPORT</Text>
          <View className="bg-slate-800/50 rounded-2xl px-4">
            <MenuItem
              icon="chatbubble-outline"
              label="Live Chat"
              onPress={() => router.push('/support/chat')}
            />
            <MenuItem
              icon="help-circle-outline"
              label="Help Center"
              onPress={() => router.push('/support/help')}
            />
            <MenuItem
              icon="document-text-outline"
              label="Terms of Service"
              onPress={() => router.push('/legal/terms')}
            />
            <MenuItem
              icon="shield-outline"
              label="Privacy Policy"
              onPress={() => router.push('/legal/privacy')}
            />
          </View>
        </View>

        {/* Danger Zone */}
        <View className="mx-6 mt-8 mb-8">
          <View className="bg-slate-800/50 rounded-2xl px-4">
            <MenuItem
              icon="log-out-outline"
              label="Sign Out"
              onPress={handleLogout}
              showChevron={false}
              danger
            />
          </View>
        </View>

        {/* App Version */}
        <View className="items-center mb-8">
          <Text className="text-slate-500 text-sm">RobotTraderHub v1.0.0</Text>
          <Text className="text-slate-600 text-xs mt-1">© 2024 All rights reserved</Text>
        </View>
      </ScrollView>
    </View>
  );
}

