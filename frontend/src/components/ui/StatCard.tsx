import type { LucideIcon } from "lucide-react";
import { useCountUp } from "@/hooks/useCountUp";
import { formatNumber } from "@/lib/format";

interface StatCardProps {
  label: string;
  value: number | string;
  suffix?: string;
  icon: LucideIcon;
  gradient: string;
  hint?: string;
  countUp?: boolean;
  delay?: number;
}

export default function StatCard({
  label,
  value,
  suffix = "",
  icon: Icon,
  gradient,
  hint,
  countUp = true,
  delay = 0,
}: StatCardProps) {
  const numeric = typeof value === "number" ? value : null;
  const animate = countUp && numeric !== null && Number.isInteger(numeric);
  const counted = useCountUp(numeric, animate ? 1600 : 0);
  const display = animate
    ? counted
    : typeof value === "string"
      ? value
      : formatNumber(numeric, 2);

  return (
    <div
      className="card group relative animate-fade-up overflow-hidden p-5 transition-transform duration-300 hover:-translate-y-1"
      style={{ animationDelay: `${delay}ms` }}
    >
      <div
        className={`absolute -right-8 -top-8 h-28 w-28 rounded-full bg-gradient-to-br ${gradient} opacity-20 blur-2xl transition-opacity duration-300 group-hover:opacity-35`}
      />
      <div className="flex items-start justify-between">
        <div className="min-w-0">
          <p className="truncate text-[13px] font-medium text-slate-500 dark:text-slate-400">
            {label}
          </p>
          <p className="mt-2 font-display text-2xl font-bold tracking-tight text-slate-800 dark:text-white sm:text-[26px]">
            {display}
            {suffix && (
              <span className="ml-0.5 text-base font-semibold text-slate-400">
                {suffix}
              </span>
            )}
          </p>
          {hint && (
            <p className="mt-1.5 text-xs text-slate-400 dark:text-slate-500">
              {hint}
            </p>
          )}
        </div>
        <div
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${gradient} text-white shadow-lg`}
        >
          <Icon size={20} strokeWidth={2.2} />
        </div>
      </div>
    </div>
  );
}
