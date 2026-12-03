import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { apiClient } from '../api/client';
import type { RoleSlug, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<User>;
  register: (payload: {
    username: string;
    email: string;
    full_name: string;
    phone?: string;
    password: string;
    confirm_password: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  hasRole: (...roles: RoleSlug[]) => boolean;
  hasPermission: (permCode: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem('stai_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [loading, setLoading] = useState<boolean>(true);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem('stai_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await apiClient.get<User>('/auth/me/');
      setUser(res.data);
      localStorage.setItem('stai_user', JSON.stringify(res.data));
    } catch {
      localStorage.removeItem('stai_access_token');
      localStorage.removeItem('stai_refresh_token');
      localStorage.removeItem('stai_user');
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (username: string, password: string): Promise<User> => {
    const res = await apiClient.post<{ access: string; refresh: string; user: User }>(
      '/auth/login/',
      { username, password }
    );
    localStorage.setItem('stai_access_token', res.data.access);
    localStorage.setItem('stai_refresh_token', res.data.refresh);
    localStorage.setItem('stai_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload: {
    username: string;
    email: string;
    full_name: string;
    phone?: string;
    password: string;
    confirm_password: string;
  }): Promise<User> => {
    const res = await apiClient.post<{ access: string; refresh: string; user: User }>(
      '/auth/register/',
      payload
    );
    localStorage.setItem('stai_access_token', res.data.access);
    localStorage.setItem('stai_refresh_token', res.data.refresh);
    localStorage.setItem('stai_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem('stai_refresh_token');
    try {
      await apiClient.post('/auth/logout/', { refresh });
    } catch {
      // ignore network error on logout
    }
    localStorage.removeItem('stai_access_token');
    localStorage.removeItem('stai_refresh_token');
    localStorage.removeItem('stai_user');
    setUser(null);
  };

  const hasRole = (...roles: RoleSlug[]) => {
    if (!user) return false;
    if (user.role_slug === 'super_admin') return true;
    return roles.includes(user.role_slug);
  };

  const hasPermission = (permCode: string) => {
    if (!user) return false;
    if (user.role_slug === 'super_admin') return true;
    return user.permissions?.includes(permCode) ?? false;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        refreshProfile,
        hasRole,
        hasPermission,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
