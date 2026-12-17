import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const api = axios.create({ baseURL: API_URL, timeout: 120000 });

api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem("pd_token");
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});

export const fileUrl = (p) => (p ? `${API_URL}${p}` : null);

/** Turn any axios error into a readable message. */
export function errMsg(e) {
  if (e.code === "ERR_NETWORK") return "Cannot reach the server. Check that the backend is running on " + API_URL + ".";
  const err = e.response?.data?.error;
  if (err) return err.fields?.length ? `${err.message} (${err.fields.join("; ")})` : err.message;
  return e.message || "Something went wrong.";
}
