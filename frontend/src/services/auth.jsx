import { createContext, useContext, useEffect, useState } from "react";
import { api } from "./api";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("pd_token")) return setReady(true);
    api.get("/api/auth/me").then((r) => setUser(r.data)).catch(() => localStorage.removeItem("pd_token")).finally(() => setReady(true));
  }, []);

  const finish = (data) => { localStorage.setItem("pd_token", data.access_token); setUser(data.user); return data.user; };
  const login = async (email, password) =>
    finish((await api.post("/api/auth/login", new URLSearchParams({ username: email, password }))).data);
  const register = async (name, email, password) =>
    finish((await api.post("/api/auth/register", { name, email, password })).data);
  const logout = () => { localStorage.removeItem("pd_token"); setUser(null); };

  return <Ctx.Provider value={{ user, ready, login, register, logout, isAdmin: user?.role === "admin" }}>{children}</Ctx.Provider>;
}
