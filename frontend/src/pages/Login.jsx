import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { errMsg } from "../services/api";
import { useAuth } from "../services/auth.jsx";
import { ErrorBox } from "../components/ui.jsx";

export default function Login() {
  const { login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault(); setError("");
    try {
      const u = mode === "login" ? await login(f.email, f.password) : await register(f.name, f.email, f.password);
      nav(u.role === "admin" ? "/admin" : "/dashboard");
    } catch (x) { setError(errMsg(x)); }
  };
  return (
    <form onSubmit={submit} className="panel mx-auto max-w-sm space-y-4">
      <h1 className="text-3xl font-bold">{mode === "login" ? "Log in" : "Create an account"}</h1>
      {mode === "register" && <div><label className="label" htmlFor="n">Name</label><input id="n" className="input" required minLength={2} value={f.name} onChange={set("name")} /></div>}
      <div><label className="label" htmlFor="e">Email</label><input id="e" type="email" className="input" required value={f.email} onChange={set("email")} /></div>
      <div><label className="label" htmlFor="p">Password</label><input id="p" type="password" className="input" required minLength={mode === "register" ? 8 : 1} value={f.password} onChange={set("password")} /></div>
      <ErrorBox>{error}</ErrorBox>
      <button className="btn-primary w-full">{mode === "login" ? "Log in" : "Create account"}</button>
      <button type="button" className="text-sm underline" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "New here? Create a citizen account" : "Already have an account? Log in"}
      </button>
    </form>
  );
}
