import { Menu, Moon, Sun } from "lucide-react";

interface TopbarProps {
  title: string;
  subtitle?: string;
  dark: boolean;
  onToggleDark: () => void;
  onOpenSidebar: () => void;
  backendOnline: boolean | null;
}

export default function Topbar({
  title,
  subtitle,
  dark,
  onToggleDark,
  onOpenSidebar,
}: TopbarProps) {
  return (
    <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-black/5 bg-white/70 px-4 py-3 backdrop-blur-xl dark:border-white/10 dark:bg-ink-950/70 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          onClick={onOpenSidebar}
          className="rounded-lg p-2 text-slate-500 hover:bg-black/5 dark:text-slate-400 dark:hover:bg-white/10 lg:hidden"
        >
          <Menu size={20} />
        </button>
        <div className="min-w-0">
          <h1 className="truncate font-display text-base font-bold tracking-tight text-slate-800 dark:text-white sm:text-lg">
            {title}
          </h1>
          {subtitle && (
            <p className="hidden truncate text-xs text-slate-400 sm:block">
              {subtitle}
            </p>
          )}
        </div>
      </div>

      <button
        onClick={onToggleDark}
        className="rounded-xl border border-black/10 bg-white/60 p-2 text-slate-500 transition-colors hover:text-brand-500 dark:border-white/10 dark:bg-white/[0.06] dark:text-slate-300 dark:hover:text-amber-300"
        title={dark ? "Switch to light mode" : "Switch to dark mode"}
      >
        {dark ? <Sun size={18} /> : <Moon size={18} />}
      </button>
    </header>
  );
}
