/**
 * Registration Screen - RobotTraderHub Mobile
 * Multi-step registration with smooth animations
 */
import React, { useState, useRef } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  Alert,
  Animated,
  Dimensions,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import * as Haptics from 'expo-haptics';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useAuthStore } from '../../stores/authStore';

const { width } = Dimensions.get('window');

interface FormData {
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  password: string;
  confirmPassword: string;
}

export default function RegisterScreen() {
  const router = useRouter();
  const { register, isLoading } = useAuthStore();
  
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState<FormData>({
    firstName: '',
    lastName: '',
    email: '',
    phone: '',
    password: '',
    confirmPassword: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [agreeTerms, setAgreeTerms] = useState(false);

  const slideAnim = useRef(new Animated.Value(0)).current;
  const progressAnim = useRef(new Animated.Value(0.33)).current;

  const animateToStep = (newStep: number) => {
    const direction = newStep > step ? -1 : 1;
    
    Animated.parallel([
      Animated.timing(slideAnim, {
        toValue: direction * width,
        duration: 300,
        useNativeDriver: true,
      }),
      Animated.timing(progressAnim, {
        toValue: newStep / 3,
        duration: 300,
        useNativeDriver: false,
      }),
    ]).start(() => {
      setStep(newStep);
      slideAnim.setValue(-direction * width);
      Animated.spring(slideAnim, {
        toValue: 0,
        tension: 50,
        friction: 10,
        useNativeDriver: true,
      }).start();
    });
  };

  const updateForm = (field: keyof FormData, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const validateStep = (): boolean => {
    switch (step) {
      case 1:
        if (!formData.firstName || !formData.lastName) {
          Alert.alert('Error', 'Please enter your full name');
          return false;
        }
        break;
      case 2:
        if (!formData.email || !formData.phone) {
          Alert.alert('Error', 'Please enter your email and phone');
          return false;
        }
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
          Alert.alert('Error', 'Please enter a valid email address');
          return false;
        }
        break;
      case 3:
        if (!formData.password || formData.password.length < 8) {
          Alert.alert('Error', 'Password must be at least 8 characters');
          return false;
        }
        if (formData.password !== formData.confirmPassword) {
          Alert.alert('Error', 'Passwords do not match');
          return false;
        }
        if (!agreeTerms) {
          Alert.alert('Error', 'Please agree to the terms and conditions');
          return false;
        }
        break;
    }
    return true;
  };

  const handleNext = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    
    if (!validateStep()) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      return;
    }

    if (step < 3) {
      animateToStep(step + 1);
    } else {
      handleRegister();
    }
  };

  const handleBack = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    if (step > 1) {
      animateToStep(step - 1);
    } else {
      router.back();
    }
  };

  const handleRegister = async () => {
    try {
      await register(formData.email, formData.password, formData.firstName, formData.lastName);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      router.replace('/onboarding');
    } catch (error: any) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      Alert.alert('Registration Failed', error.message || 'Please try again');
    }
  };

  const renderStep1 = () => (
    <>
      <View className="mb-4">
        <Text className="text-slate-400 mb-2">First Name</Text>
        <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
          <Ionicons name="person-outline" size={20} color="#94A3B8" />
          <TextInput
            placeholder="John"
            placeholderTextColor="#64748B"
            value={formData.firstName}
            onChangeText={(v) => updateForm('firstName', v)}
            className="flex-1 ml-3 text-white text-base"
          />
        </View>
      </View>

      <View className="mb-4">
        <Text className="text-slate-400 mb-2">Last Name</Text>
        <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
          <Ionicons name="person-outline" size={20} color="#94A3B8" />
          <TextInput
            placeholder="Doe"
            placeholderTextColor="#64748B"
            value={formData.lastName}
            onChangeText={(v) => updateForm('lastName', v)}
            className="flex-1 ml-3 text-white text-base"
          />
        </View>
      </View>
    </>
  );

  const renderStep2 = () => (
    <>
      <View className="mb-4">
        <Text className="text-slate-400 mb-2">Email Address</Text>
        <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
          <Ionicons name="mail-outline" size={20} color="#94A3B8" />
          <TextInput
            placeholder="john@example.com"
            placeholderTextColor="#64748B"
            value={formData.email}
            onChangeText={(v) => updateForm('email', v)}
            keyboardType="email-address"
            autoCapitalize="none"
            className="flex-1 ml-3 text-white text-base"
          />
        </View>
      </View>

      <View className="mb-4">
        <Text className="text-slate-400 mb-2">Phone Number</Text>
        <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
          <Ionicons name="call-outline" size={20} color="#94A3B8" />
          <TextInput
            placeholder="+1 (555) 000-0000"
            placeholderTextColor="#64748B"
            value={formData.phone}
            onChangeText={(v) => updateForm('phone', v)}
            keyboardType="phone-pad"
            className="flex-1 ml-3 text-white text-base"
          />
        </View>
      </View>
    </>
  );

  const renderStep3 = () => (
    <>
      <View className="mb-4">
        <Text className="text-slate-400 mb-2">Password</Text>
        <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
          <Ionicons name="lock-closed-outline" size={20} color="#94A3B8" />
          <TextInput
            placeholder="••••••••"
            placeholderTextColor="#64748B"
            value={formData.password}
            onChangeText={(v) => updateForm('password', v)}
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

      <View className="mb-6">
        <Text className="text-slate-400 mb-2">Confirm Password</Text>
        <View className="flex-row items-center bg-slate-800/50 border border-slate-700 rounded-2xl px-4 py-4">
          <Ionicons name="lock-closed-outline" size={20} color="#94A3B8" />
          <TextInput
            placeholder="••••••••"
            placeholderTextColor="#64748B"
            value={formData.confirmPassword}
            onChangeText={(v) => updateForm('confirmPassword', v)}
            secureTextEntry={!showPassword}
            className="flex-1 ml-3 text-white text-base"
          />
        </View>
      </View>

      {/* Password Strength */}
      <View className="bg-slate-800/50 rounded-xl p-4 mb-6">
        <Text className="text-slate-400 text-sm mb-2">Password Requirements:</Text>
        <View className="flex-row items-center mb-1">
          <Ionicons 
            name={formData.password.length >= 8 ? "checkmark-circle" : "ellipse-outline"} 
            size={16} 
            color={formData.password.length >= 8 ? "#10B981" : "#64748B"} 
          />
          <Text className={`ml-2 ${formData.password.length >= 8 ? 'text-emerald-400' : 'text-slate-500'}`}>
            At least 8 characters
          </Text>
        </View>
        <View className="flex-row items-center mb-1">
          <Ionicons 
            name={/[A-Z]/.test(formData.password) ? "checkmark-circle" : "ellipse-outline"} 
            size={16} 
            color={/[A-Z]/.test(formData.password) ? "#10B981" : "#64748B"} 
          />
          <Text className={`ml-2 ${/[A-Z]/.test(formData.password) ? 'text-emerald-400' : 'text-slate-500'}`}>
            One uppercase letter
          </Text>
        </View>
        <View className="flex-row items-center">
          <Ionicons 
            name={/[0-9]/.test(formData.password) ? "checkmark-circle" : "ellipse-outline"} 
            size={16} 
            color={/[0-9]/.test(formData.password) ? "#10B981" : "#64748B"} 
          />
          <Text className={`ml-2 ${/[0-9]/.test(formData.password) ? 'text-emerald-400' : 'text-slate-500'}`}>
            One number
          </Text>
        </View>
      </View>

      {/* Terms */}
      <TouchableOpacity 
        onPress={() => setAgreeTerms(!agreeTerms)}
        className="flex-row items-start"
      >
        <View className={`w-6 h-6 rounded-md border ${agreeTerms ? 'bg-emerald-500 border-emerald-500' : 'border-slate-600'} items-center justify-center`}>
          {agreeTerms && <Ionicons name="checkmark" size={16} color="white" />}
        </View>
        <Text className="flex-1 ml-3 text-slate-400 text-sm">
          I agree to the <Text className="text-emerald-400">Terms of Service</Text> and{' '}
          <Text className="text-emerald-400">Privacy Policy</Text>
        </Text>
      </TouchableOpacity>
    </>
  );

  const stepTitles = [
    { title: 'Personal Info', subtitle: "Let's get to know you" },
    { title: 'Contact Details', subtitle: 'How can we reach you?' },
    { title: 'Create Password', subtitle: 'Secure your account' },
  ];

  return (
    <LinearGradient
      colors={['#0F172A', '#1E293B', '#0F172A']}
      style={{ flex: 1 }}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        className="flex-1"
      >
        <ScrollView className="flex-1">
          <View className="px-6 pt-16 pb-8">
            {/* Header */}
            <TouchableOpacity onPress={handleBack} className="mb-6">
              <Ionicons name="arrow-back" size={28} color="white" />
            </TouchableOpacity>

            {/* Progress Bar */}
            <View className="h-2 bg-slate-800 rounded-full mb-8 overflow-hidden">
              <Animated.View 
                className="h-full bg-emerald-500 rounded-full"
                style={{ 
                  width: progressAnim.interpolate({
                    inputRange: [0, 1],
                    outputRange: ['0%', '100%'],
                  }),
                }}
              />
            </View>

            {/* Step Indicator */}
            <View className="flex-row justify-center mb-8">
              {[1, 2, 3].map((s) => (
                <View key={s} className="flex-row items-center">
                  <View className={`w-8 h-8 rounded-full items-center justify-center ${
                    step >= s ? 'bg-emerald-500' : 'bg-slate-700'
                  }`}>
                    {step > s ? (
                      <Ionicons name="checkmark" size={18} color="white" />
                    ) : (
                      <Text className="text-white font-semibold">{s}</Text>
                    )}
                  </View>
                  {s < 3 && (
                    <View className={`w-12 h-1 mx-2 ${step > s ? 'bg-emerald-500' : 'bg-slate-700'}`} />
                  )}
                </View>
              ))}
            </View>

            {/* Title */}
            <View className="items-center mb-8">
              <Text className="text-3xl font-bold text-white mb-2">
                {stepTitles[step - 1].title}
              </Text>
              <Text className="text-slate-400">
                {stepTitles[step - 1].subtitle}
              </Text>
            </View>

            {/* Form */}
            <Animated.View style={{ transform: [{ translateX: slideAnim }] }}>
              {step === 1 && renderStep1()}
              {step === 2 && renderStep2()}
              {step === 3 && renderStep3()}
            </Animated.View>

            {/* Next Button */}
            <TouchableOpacity
              onPress={handleNext}
              disabled={isLoading}
              className="mt-8"
            >
              <LinearGradient
                colors={['#10B981', '#059669']}
                start={{ x: 0, y: 0 }}
                end={{ x: 1, y: 0 }}
                className="py-4 rounded-2xl items-center"
              >
                <Text className="text-white font-semibold text-lg">
                  {step < 3 ? 'Continue' : (isLoading ? 'Creating Account...' : 'Create Account')}
                </Text>
              </LinearGradient>
            </TouchableOpacity>

            {/* Login Link */}
            <View className="flex-row justify-center mt-8">
              <Text className="text-slate-400">Already have an account? </Text>
              <TouchableOpacity onPress={() => router.replace('/(auth)/login')}>
                <Text className="text-emerald-400 font-semibold">Sign In</Text>
              </TouchableOpacity>
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </LinearGradient>
  );
}

