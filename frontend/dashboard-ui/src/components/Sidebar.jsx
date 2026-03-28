import { useMemo } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Settings,
  LogOut,
  Users,
  DollarSign,
  Package,
  Bot,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function Sidebar({ isOpen }) {
  const { isDark } = useTheme();
  const { logout } = useAuth();
  const navigate = useNavigate();

  const menuItems = useMemo(
    () => [
      { label: "Dashboard", icon: BarChart3, to: "/" },
      { label: "Forecast", icon: BookOpen, to: "/forecast" },
      { label: "Churn", icon: Users, to: "/churn" },
      { label: "Price", icon: DollarSign, to: "/price" },
      { label: "Inventory", icon: Package, to: "/inventory" },
      { label: "AI Chatbot", icon: Bot, to: "/chatbot" },
      { label: "Settings", icon: Settings, to: "/settings" },
    ],
    []
  );

  const handleLogout = () => {
    logout();
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/auth/login", { replace: true });
  };

  return (
    <aside
      className={[
        "sticky top-0 h-screen shrink-0 border-r transition-all duration-300 ease-in-out flex flex-col overflow-hidden z-30",
        isDark
          ? "bg-slate-950 border-slate-800"
          : "bg-white border-slate-200",
        isOpen ? "w-64" : "w-20",
      ].join(" ")}
    >
      <div
        className={[
          "h-16 px-4 flex items-center shrink-0 border-b",
          isDark ? "border-slate-800" : "border-slate-200",
        ].join(" ")}
      >
        <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shrink-0">
          <BarChart3 className="w-6 h-6 text-white" />
        </div>

        {isOpen && (
          <div className="ml-3 min-w-0">
            <p
              className={[
                "text-sm font-semibold leading-4 truncate",
                isDark ? "text-slate-100" : "text-slate-900",
              ].join(" ")}
            >
              Analytics Pro
            </p>
            <p
              className={[
                "text-xs truncate",
                isDark ? "text-slate-400" : "text-slate-500",
              ].join(" ")}
            >
              Dashboard
            </p>
          </div>
        )}
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-1">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                [
                  "group flex items-center gap-3 rounded-xl px-3 py-3 transition-colors",
                  isActive
                    ? isDark
                      ? "bg-blue-950/60 text-blue-300"
                      : "bg-blue-50 text-blue-700"
                    : isDark
                    ? "text-slate-300 hover:bg-slate-900 hover:text-white"
                    : "text-slate-700 hover:bg-slate-50 hover:text-slate-900",
                ].join(" ")
              }
            >
              <Icon className="w-5 h-5 text-blue-600 shrink-0" />
              {isOpen && (
                <span className="text-sm font-medium whitespace-nowrap truncate">
                  {item.label}
                </span>
              )}
            </NavLink>
          );
        })}
      </div>

      <div
        className={[
          "p-3 shrink-0 border-t",
          isDark
            ? "border-slate-800 bg-slate-950"
            : "border-slate-200 bg-white",
        ].join(" ")}
      >
        <button
          onClick={handleLogout}
          className={[
            "w-full flex items-center gap-3 rounded-xl px-3 py-3 transition",
            isDark
              ? "text-slate-300 hover:bg-slate-900"
              : "text-slate-700 hover:bg-slate-50",
          ].join(" ")}
          type="button"
        >
          <LogOut
            className={[
              "w-5 h-5 shrink-0",
              isDark ? "text-slate-400" : "text-slate-500",
            ].join(" ")}
          />
          {isOpen && <span className="text-sm font-medium">Logout</span>}
        </button>
      </div>
    </aside>
  );
}