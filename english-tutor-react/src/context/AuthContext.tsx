/**
 * AuthContext — user session, JWT token, login/logout.
 *
 * PLATFORM MIGRATION NOTE:
 * Replace localStorage with expo-secure-store for React Native:
 *   import * as SecureStore from 'expo-secure-store';
 *   await SecureStore.setItemAsync('token', token);
 *   await SecureStore.getItemAsync('token');
 */

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { AuthResult } from '../api/client';

interface User {
  user_id: number;
  username?: string;
  display_name: string;
  native_lang: string;
  avatar: string;
  xp?: number;
  level?: number;
  age?: number;
}

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  setAuth: (result: AuthResult) => void;
  logout: () => void;
  isDemoMode: boolean;
  setDemoMode: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const DEMO_USER: User = {
  user_id: 0,
  username: 'demo',
  display_name: 'Demo Learner',
  native_lang: 'hi',
  avatar: 'bear',
  xp: 0,
  level: 1,
};

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isDemoMode, setIsDemoMode] = useState(false);

  // Restore session from localStorage on mount
  useEffect(() => {
    const savedToken = localStorage.getItem('et_token');
    const savedUser = localStorage.getItem('et_user');
    if (savedToken && savedUser) {
      try {
        setToken(savedToken);
        setUser(JSON.parse(savedUser));
      } catch {
        localStorage.removeItem('et_token');
        localStorage.removeItem('et_user');
      }
    }
    setIsLoading(false);
  }, []);

  const setAuth = (result: AuthResult) => {
    const u: User = {
      user_id: result.user_id,
      display_name: result.display_name,
      native_lang: result.native_lang,
      avatar: result.avatar,
      age: result.age,
    };
    setUser(u);
    setToken(result.access_token);
    setIsDemoMode(false);
    localStorage.setItem('et_token', result.access_token);
    localStorage.setItem('et_user', JSON.stringify(u));
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    setIsDemoMode(false);
    localStorage.removeItem('et_token');
    localStorage.removeItem('et_user');
  };

  const setDemoMode = () => {
    setUser(DEMO_USER);
    setToken('');
    setIsDemoMode(true);
  };

  return (
    <AuthContext.Provider value={{ user, token, isLoading, setAuth, logout, isDemoMode, setDemoMode }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuthContext(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuthContext must be used inside AuthProvider');
  return ctx;
}
