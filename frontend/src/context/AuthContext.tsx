import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import { apiClient } from '../api/client';
import type { TokenResponse, User } from '../types/api';

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (payload: {
    username: string;
    password: string;
    display_name: string;
    email?: string;
    currency?: string;
  }) => Promise<void>;
  updateUser: (updated: User) => void;
  changeCurrency: (currency: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('hisab_token'));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem('hisab_user');
    return raw ? (JSON.parse(raw) as User) : null;
  });
  const [loading, setLoading] = useState<boolean>(Boolean(token && !user));
  const skipNextFetch = useRef(false);

  useEffect(() => {
    if (!token) return;
    if (skipNextFetch.current) {
      skipNextFetch.current = false;
      return;
    }
    let active = true;
    apiClient
      .get<User>('/auth/me')
      .then((res) => {
        if (!active) return;
        setUser(res.data);
        localStorage.setItem('hisab_user', JSON.stringify(res.data));
      })
      .catch(() => {
        if (!active) return;
        setToken(null);
        setUser(null);
        localStorage.removeItem('hisab_token');
        localStorage.removeItem('hisab_user');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const persistSession = (data: TokenResponse) => {
    skipNextFetch.current = true;
    localStorage.setItem('hisab_token', data.access_token);
    localStorage.setItem('hisab_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    setLoading(false);
  };

  const login = async (username: string, password: string) => {
    const res = await apiClient.post<TokenResponse>('/auth/login', { username, password });
    persistSession(res.data);
  };

  const register = async (payload: {
    username: string;
    password: string;
    display_name: string;
    email?: string;
    currency?: string;
  }) => {
    const res = await apiClient.post<TokenResponse>('/auth/register', payload);
    persistSession(res.data);
  };

  const updateUser = (updated: User) => {
    localStorage.setItem('hisab_user', JSON.stringify(updated));
    setUser(updated);
  };

  const changeCurrency = async (currency: string) => {
    const res = await apiClient.put<User>('/auth/me', { currency });
    updateUser(res.data);
  };

  const logout = () => {
    localStorage.removeItem('hisab_token');
    localStorage.removeItem('hisab_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, updateUser, changeCurrency, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
