/**
 * Login Screen - RobotTraderHub Mobile
 * Modern animated login with biometric support
 */
import React, { useState, useRef, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  Platform,
  Keyboard,
  TouchableWithoutFeedback,
  Alert,
  Animated,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import * as LocalAuthentication from 'expo-local-authentication';
import * as Haptics from 'expo-haptics';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useAuthStore } from '../../stores/authStore';

export default function LoginScreen() {
  const router = useRouter();
  const { login, isLoading } = useAuthStore();
  
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [hasBiometrics, setHasBiometrics] = useState(false);
  
  // Animations
  const fadeAnim = useRef(new Animated.Value(0)).current;
  const slideAnim = useRef(new Animated.Value(50)).current;
  const logoScale = useRef(new Animated.Value(0.8)).current;

  useEffect(() => {
    // Check biometric availability
    checkBiometrics();
    
    // Start animations
    Animated.parallel([
      Animated.timing(fadeAnim, {
        toValue: 1,
        duration: 600,
        useNativeDriver: true,
      }),
      Animated.spring(slideAnim, {
        toValue: 0,
        tension: 50,
        friction: 8,
        useNativeDriver: true,
      }),
      Animated.spring(logoScale, {
        toValue: 1,
        tension: 100,
        friction: 8,
        useNativeDriver: true,
      }),
    ]).start();
  }, []);

  const checkBiometrics = async () => {
    const compatible = await LocalAuthentication.hasHardwareAsync();
    const enrolled = await LocalAuthentication.isEnrolledAsync();
    setHasBiometrics(compatible && enrolled);
  };

  const handleBiometricAuth = async () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    
    const result = await LocalAuthentication.authenticateAsync({
      promptMessage: 'Sign in to RobotTraderHub',
      cancelLabel: 'Use Password',
      disableDeviceFallback: false,
    });

    if (result.success) {
      // TODO: Get stored credentials and login
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      router.replace('/(tabs)');
    }
  };

  const handleLogin = async () => {
    if (!email || !password) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Error', 'Please enter email and password');
      return;
    }

    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    
    try {
      await login(email, password);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      router.replace('/(tabs)');
    } catch (error: any) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Login Failed', error.message || 'Invalid credentials');
    }
  };

  return (
    <TouchableWithoutFeedback onPress={Keyboard.dismiss}>
      <LinearGradient
        colors={['#0F172A', '#1E293B', '#0F172A']}
        style={{ flex: 1 }}
      >
        <KeyboardAvoidingView
          behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
          className="flex-1"
        >
          <View className="flex-1 px-6 justify-center">
            {/* Logo */}
            <Animated.View 
              style={{ 
                transform: [{ scale: logoScale }],
                opacity: fadeAnim,
              }}
              className="items-center mb-12"
            >
              <View className="w-20 h-20 bg-emerald-500 rounded-2xl items-center justify-center mb-4 shadow-lg">
                <Ionicons name="layers" size={40} color="white" />
              </View>
              <Text className="text-3xl font-bold text-white">
                Robot<Text className="text-emerald-400">Trader</Text>Hub
              </Text>
              <Text className="text-slate-400 mt-2">
                Automated Trading Excellence
              </Text>
            </Animated.View>

            {/* Form */}
            <Animated.View
              style={{
                opacity: fadeAnim,
                transform: [{ translateY: slideAnim }],
              }}
            >
              {/* Email Input */}
              <View className="mb-4">
                <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
                  <Ionicons name="mail-outline" size={20} color="#94A3B8" />
                  <TextInput
                    placeholder="Email address"
                    placeholderTextColor="#64748B"
                    value={email}
                    onChangeText={setEmail}
                    keyboardType="email-address"
                    autoCapitalize="none"
                    className="flex-1 ml-3 text-white text-base"
                  />
                </View>
              </View>

              {/* Password Input */}
              <View className="mb-6">
                <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
                  <Ionicons name="lock-closed-outline" size={20} color="#94A3B8" />
                  <TextInput
                    placeholder="Password"
                    placeholderTextColor="#64748B"
                    value={password}
                    onChangeText={setPassword}
                    secureTextEntry={!showPassword}
                    className="flex-1 ml-3 text-white text-base"
                  />
                  <TouchableOpacity onPress={() => setShowPassword(!showPassword)}>
                    <Ionicons 
                      name={showPassword ? "eye-off-outline" : "eye-outline"} 
                      size={20} 
                      color="#94A3B8" 
                    />
                  </TouchableOpacity>
                </View>
              </View>

              {/* Forgot Password */}
              <TouchableOpacity 
                className="mb-6"
                onPress={() => router.push('/(auth)/forgot-password')}
              >
                <Text className="text-emerald-400 text-center">
                  Forgot Password?
                </Text>
              </TouchableOpacity>

              {/* Login Button */}
              <TouchableOpacity
                onPress={handleLogin}
                disabled={isLoading}
                className="mb-4"
              >
                <LinearGradient
                  colors={['#10B981', '#059669']}
                  start={{ x: 0, y: 0 }}
                  end={{ x: 1, y: 0 }}
                  className="py-4 rounded-2xl items-center"
                >
                  {isLoading ? (
                    <Text className="text-white font-semibold text-lg">
                      Signing in...
                    </Text>
                  ) : (
                    <Text className="text-white font-semibold text-lg">
                      Sign In
                    </Text>
                  )}
                </LinearGradient>
              </TouchableOpacity>

              {/* Biometric Auth */}
              {hasBiometrics && (
                <TouchableOpacity
                  onPress={handleBiometricAuth}
                  className="flex-row items-center justify-center py-4 border border-slate-700 rounded-2xl mb-6"
                >
                  <Ionicons name="finger-print" size={24} color="#10B981" />
                  <Text className="text-white ml-2">Use Biometrics</Text>
                </TouchableOpacity>
              )}

              {/* Divider */}
              <View className="flex-row items-center my-6">
                <View className="flex-1 h-px bg-slate-700" />
                <Text className="text-slate-500 mx-4">or continue with</Text>
                <View className="flex-1 h-px bg-slate-700" />
              </View>

              {/* Social Login */}
              <View className="flex-row justify-center gap-4">
                <TouchableOpacity className="w-14 h-14 bg-slate-800 border border-slate-700 rounded-2xl items-center justify-center">
                  <Ionicons name="logo-google" size={24} color="white" />
                </TouchableOpacity>
                <TouchableOpacity className="w-14 h-14 bg-slate-800 border border-slate-700 rounded-2xl items-center justify-center">
                  <Ionicons name="logo-apple" size={24} color="white" />
                </TouchableOpacity>
              </View>
            </Animated.View>

            {/* Sign Up Link */}
            <View className="flex-row justify-center mt-8">
              <Text className="text-slate-400">Don't have an account? </Text>
              <TouchableOpacity onPress={() => router.push('/(auth)/register')}>
                <Text className="text-emerald-400 font-semibold">Sign Up</Text>
              </TouchableOpacity>
            </View>
          </View>
        </KeyboardAvoidingView>
      </LinearGradient>
    </TouchableWithoutFeedback>
  );
}

