import type { ReactNode } from "react";

interface ChartCardProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  className?: string;
  action?: ReactNode;
  loading?: boolean;
  delay?: number;
}

export default function ChartCard({
  title,
  subtitle,
  children,
  className = "",
  action,
  loading = false,
  delay = 0,
}: ChartCardProps) {
  return (
    <div
      className={`card animate-fade-up overflow-hidden ${className}`}
      style={{ animationDelay: `${delay}ms` }}
    >
      <div className="flex items-start justify-between gap-4 border-b border-black/5 px-5 py-4 dark:border-white/10">
        <div>
          <h3 className="font-display text-[15px] font-semibold text-slate-800 dark:text-white">
            {title}
          </h3>
          {subtitle && (
            <p className="mt-0.5 text-xs text-slate-400 dark:text-slate-500">
              {subtitle}
            </p>
          )}
        </div>
        <div className="flex items-center gap-3">
          {loading && (
            <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-brand-500" />
          )}
          {action}
        </div>
      </div>
      <div className={`p-4 transition-opacity ${loading ? "opacity-60" : ""}`}>
        {children}
      </div>
    </div>
  );
}
