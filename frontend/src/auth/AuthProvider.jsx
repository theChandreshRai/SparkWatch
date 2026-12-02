import { createContext, useContext, useEffect, useState } from "react";
import { apiRequest, getAccessToken, setAccessToken } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getAccessToken()) {
      setLoading(false);
      return;
    }
    apiRequest("/api/v1/auth/me")
      .then(setUser)
      .catch(() => setAccessToken(null))
      .finally(() => setLoading(false));
  }, []);

  async function login(email, password) {
    const result = await apiRequest("/api/v1/auth/login", {
      method: "POST",
      body: { email, password },
    });
    setAccessToken(result.access_token);
    try {
      const profile = await apiRequest("/api/v1/auth/me");
      setUser(profile);
      return profile;
    } catch (error) {
      setAccessToken(null);
      throw error;
    }
  }

  function logout() {
    setAccessToken(null);
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
