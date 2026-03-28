import { useState } from "react";
import Sidebar from "../components/Sidebar.jsx";
import TopNav from "../components/TopNav.jsx";
import Dashboard from "../components/Dashboard.jsx";
import AIAssistant from "../components/AIAssistant.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

export default function DashboardPage() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const { isDark } = useTheme();

  return (
    <div
      className={[
        "flex h-screen w-screen overflow-hidden",
        isDark ? "bg-slate-900" : "bg-slate-50",
      ].join(" ")}
    >
      <Sidebar isOpen={sidebarOpen} />

      <div className="flex-1 min-w-0 flex flex-col h-screen overflow-hidden">
        <TopNav onMenuClick={() => setSidebarOpen((v) => !v)} />

        <main
          className={[
            "flex-1 min-w-0 w-full overflow-y-auto overflow-x-hidden",
            isDark ? "bg-slate-900" : "bg-slate-50",
          ].join(" ")}
        >
          <div
            className={[
              "w-full max-w-none min-h-full",
              isDark ? "bg-slate-900" : "bg-slate-50",
            ].join(" ")}
          >
            <Dashboard />
          </div>
        </main>
      </div>

      <AIAssistant />
    </div>
  );
}