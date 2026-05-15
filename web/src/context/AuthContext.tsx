import { ReactNode, createContext, useContext, useEffect, useMemo, useState } from "react";

import api, { AUTH_TOKEN_KEY, AUTH_UNAUTHORIZED_EVENT, AUTH_USER_KEY } from "../api/client";
import type { User } from "../types";

type AuthContextValue = {
  token: string | null;
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(AUTH_TOKEN_KEY));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem(AUTH_USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  });

  function clearSession() {
    localStorage.removeItem(AUTH_TOKEN_KEY);
    localStorage.removeItem(AUTH_USER_KEY);
    setToken(null);
    setUser(null);
  }

  useEffect(() => {
    if (!token) {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem(AUTH_USER_KEY);
    }
  }, [token]);

  useEffect(() => {
    window.addEventListener(AUTH_UNAUTHORIZED_EVENT, clearSession);
    return () => window.removeEventListener(AUTH_UNAUTHORIZED_EVENT, clearSession);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      user,
      async login(email: string, password: string) {
        const tokenResponse = await api.post("/api/auth/login", { username: email, password: password });
        const nextToken = tokenResponse.data.access_token as string;
        localStorage.setItem(AUTH_TOKEN_KEY, nextToken);
        setToken(nextToken);

        const userResponse = await api.get("/api/auth/me", {
          headers: { Authorization: `Bearer ${nextToken}` }
        });
        const nextUser = userResponse.data as User;
        localStorage.setItem(AUTH_USER_KEY, JSON.stringify(nextUser));
        setUser(nextUser);
      },
      logout() {
        clearSession();
      }
    }),
    [token, user]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
