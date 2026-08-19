import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";
import Api from "@/lib/api";
import { useDarkMode } from "@/hooks/useDarkMode";

const titles: Record<string, [string, string]> = {
  "/": ["Dashboard", "Reported suicides across Indian states — trends, causes & forecasts"],
  "/explorer": ["Data Explorer", "Browse and filter the dataset"],
  "/causes": ["Causes & Forecast", "Extended timeline 2001–2012 + 2018–2022"],
  "/predict": ["Predictor", "Estimate reported suicide counts"],
  "/about": ["About Project", "Data source, coverage and method"],
};

export default function AppLayout() {
  const { dark, toggle } = useDarkMode();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [online, setOnline] = useState<boolean | null>(null);
  const location = useLocation();

  useEffect(() => {
    Api.health()
      .then(() => setOnline(true))
      .catch(() => setOnline(false));
  }, []);

  useEffect(() => {
    setSidebarOpen(false);
    window.scrollTo({ top: 0 });
  }, [location.pathname]);

  const [title, subtitle] = titles[location.pathname] ?? ["Dashboard", ""];

  return (
    <div className="min-h-screen bg-orange-50 text-slate-800 transition-colors dark:bg-ink-950 dark:text-slate-200">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="lg:pl-64">
        <Topbar
          title={title}
          subtitle={subtitle}
          dark={dark}
          onToggleDark={toggle}
          onOpenSidebar={() => setSidebarOpen(true)}
          backendOnline={online}
        />
        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
