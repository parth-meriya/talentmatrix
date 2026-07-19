"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/services/api";

interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (credentials: { email?: string; enrollment_number?: string; password: string }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const savedToken = localStorage.getItem("tm_token");
    const savedUser = localStorage.getItem("tm_user");
    
    if (savedToken && savedUser) {
      setToken(savedToken);
      setUser(JSON.parse(savedUser));
    }
    setLoading(false);
  }, []);

  const login = async (credentials: { email?: string; enrollment_number?: string; password: string }) => {
    setLoading(true);
    try {
      const response = await api.login(credentials);
      const { access_token, refresh_token, role, user_id, email } = response;
      
      const userData: User = {
        id: user_id,
        email: email,
        role: role,
        full_name: role === "student" ? "Student Candidate" : role === "super_admin" ? "Super Admin" : "Institute Admin"
      };
      
      setToken(access_token);
      setUser(userData);
      
      localStorage.setItem("tm_token", access_token);
      localStorage.setItem("tm_refresh_token", refresh_token);
      localStorage.setItem("tm_user", JSON.stringify(userData));
      
      // Role-based routing
      if (role === "student") {
        router.push("/student");
      } else if (role === "institute_admin") {
        router.push("/institute");
      } else if (role === "super_admin") {
        router.push("/admin");
      } else {
        router.push("/");
      }
    } catch (error) {
      setLoading(false);
      throw error;
    }
    setLoading(false);
  };

  const logout = () => {
    if (user?.email) {
      api.logout(user.email).catch(() => {});
    }
    setToken(null);
    setUser(null);
    localStorage.removeItem("tm_token");
    localStorage.removeItem("tm_refresh_token");
    localStorage.removeItem("tm_user");
    router.push("/login");
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        login,
        logout
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
