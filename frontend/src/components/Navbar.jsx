import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../services/auth.jsx";

export function Logo() {
  return (
    <span className="flex items-center gap-2 font-display text-2xl font-bold text-white">
      <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
        <rect width="28" height="28" rx="6" fill="#F5B700" />
        <path d="M14 3v5M14 11v5M14 19v6" stroke="#161A1D" strokeWidth="3" strokeLinecap="round" />
      </svg>
      RoadWatch AI
    </span>
  );
}

export default function Navbar() {
  const { user, logout, isAdmin } = useAuth();
  const [open, setOpen] = useState(false);
  const link = ({ isActive }) => `rounded px-3 py-2 font-medium ${isActive ? "bg-asphalt-600 text-line" : "text-concrete-200 hover:text-white"}`;
  return (
    <header className="bg-asphalt-800">
      <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3" aria-label="Main">
        <Link to="/" aria-label="RoadWatch AI home"><Logo /></Link>
        <button className="rounded p-2 text-white md:hidden" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Toggle menu">
          <svg width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 6h18M3 12h18M3 18h18" /></svg>
        </button>
        <div className={`${open ? "flex" : "hidden"} absolute left-0 right-0 top-14 z-20 flex-col gap-1 bg-asphalt-800 p-4 md:static md:flex md:flex-row md:items-center md:p-0`} onClick={() => setOpen(false)}>
          <NavLink to="/detect" className={link}>Detect</NavLink>
          <NavLink to="/report" className={link}>Report</NavLink>
          <NavLink to="/dashboard" className={link}>Dashboard</NavLink>
          {isAdmin && <NavLink to="/admin" className={link}>Admin</NavLink>}
          {user ? (
            <button onClick={logout} className="btn-ghost !py-1.5">Log out ({user.name.split(" ")[0]})</button>
          ) : (
            <Link to="/login" className="btn-primary !py-1.5">Log in</Link>
          )}
        </div>
      </nav>
    </header>
  );
}
