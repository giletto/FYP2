import { useState } from "react";
import Sidebar from "../components/Sidebar.jsx";
import TopNav from "../components/TopNav.jsx";
import ForecastChart from "../components/ForecastChart.jsx";
import AIAssistant from "../components/AIAssistant.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

export default function ForecastPage() {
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

        <main className="flex-1 min-w-0 w-full overflow-y-auto overflow-x-hidden">
          <div className="w-full p-6 md:p-8 space-y-8">
            <div>
              <h1
                className={[
                  "text-3xl font-bold",
                  isDark ? "text-slate-100" : "text-gray-900",
                ].join(" ")}
              >
                Forecast
              </h1>
              <p
                className={[
                  "mt-1",
                  isDark ? "text-slate-400" : "text-gray-600",
                ].join(" ")}
              >
                AI-powered sales forecasting and prediction overview with
                interactive chart selection.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-6">
              <ForecastChart />
            </div>
          </div>
        </main>
      </div>

      <AIAssistant />
    </div>
  );
}