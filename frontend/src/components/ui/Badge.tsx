interface BadgeProps {
  children: React.ReactNode;
  tone?: "green" | "red" | "amber" | "neutral" | "brand";
}

const tones: Record<string, string> = {
  green: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  red: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  amber: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  brand: "bg-brand-500/15 text-brand-400 border-brand-500/30",
  neutral: "bg-white/8 text-slate-400 border-white/10",
};

export default function Badge({ children, tone = "neutral" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${tones[tone]}`}
    >
      {children}
    </span>
  );
}
