import { NavLink } from "react-router-dom";
import {
  BarChart3,
  Info,
  LayoutDashboard,
  Sparkles,
  X,
  Activity,
  TrendingUp,
} from "lucide-react";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/explorer", label: "Data Explorer", icon: BarChart3 },
  { to: "/causes", label: "Causes & Forecast", icon: TrendingUp },
  { to: "/predict", label: "Predictor", icon: Sparkles },
  { to: "/about", label: "About Project", icon: Info },
];

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

export default function Sidebar({ open, onClose }: SidebarProps) {
  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-black/5 bg-white/90 backdrop-blur-xl transition-transform duration-300 dark:border-white/10 dark:bg-ink-900/90 lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand */}
        <div className="flex items-center justify-between gap-3 px-5 py-5">
          <NavLink to="/" className="flex items-center gap-3" onClick={onClose}>
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-rose-500 shadow-glow">
              <Activity size={20} className="text-white" />
            </span>
            <span className="leading-tight">
              <span className="block font-display text-[15px] font-bold tracking-tight text-slate-800 dark:text-white">
                Suicides<span className="text-gradient"> · India</span>
              </span>
            <span className="block text-[10px] font-medium uppercase tracking-widest text-slate-400">
              Data Analysis
            </span>
            </span>
          </NavLink>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-black/5 dark:hover:bg-white/10 lg:hidden"
          >
            <X size={18} />
          </button>
        </div>

        {/* Nav */}
        <nav className="mt-2 flex-1 space-y-1 px-3">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onClose}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? "bg-gradient-to-r from-brand-500 to-rose-500 text-white shadow-glow"
                    : "text-slate-500 hover:bg-black/5 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white"
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="border-t border-black/5 px-5 py-4 dark:border-white/10">
          <p className="text-[11px] text-slate-400">
            Data source: National Crime Records Bureau (NCRB), India
          </p>
        </div>
      </aside>
    </>
  );
}
