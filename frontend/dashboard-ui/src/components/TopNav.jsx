import { useMemo, useRef, useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bell,
  Menu,
  Search,
  Settings,
  CheckCircle2,
  AlertTriangle,
  TrendingUp,
  X,
  LogOut,
  User,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function TopNav({ onMenuClick }) {
  const { isDark } = useTheme();
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [showNotifications, setShowNotifications] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const panelRef = useRef(null);

  const notifications = useMemo(
    () => [
      {
        id: 1,
        title: "Forecast updated",
        message: "Your latest 7-day forecast has been refreshed.",
        type: "info",
        time: "Just now",
      },
      {
        id: 2,
        title: "Churn risk detected",
        message: "Some customers are currently flagged as at risk.",
        type: "warning",
        time: "5 mins ago",
      },
      {
        id: 3,
        title: "Revenue trend improved",
        message: "Monthly revenue trend is showing positive movement.",
        type: "success",
        time: "Today",
      },
    ],
    []
  );

  useEffect(() => {
    function handleClickOutside(event) {
      if (panelRef.current && !panelRef.current.contains(event.target)) {
        setShowNotifications(false);
        setShowProfileMenu(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const unreadCount = notifications.length;

  const getIcon = (type) => {
    if (type === "warning") {
      return <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />;
    }

    if (type === "success") {
      return <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />;
    }

    return <TrendingUp className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />;
  };

  const initials =
    user?.fullName
      ?.split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("") || "AB";

  const handleLogout = () => {
    logout();
    navigate("/auth/login");
  };

  return (
    <header
      className={[
        "sticky top-0 z-20 h-16 w-full px-4 md:px-6 flex items-center justify-between border-b",
        isDark
          ? "bg-slate-950 border-slate-800"
          : "bg-white border-slate-200",
      ].join(" ")}
    >
      <div className="flex items-center gap-3 flex-1 min-w-0">
        <button
          onClick={onMenuClick}
          className={[
            "p-2 rounded-lg transition",
            isDark
              ? "bg-slate-900 hover:bg-slate-800"
              : "bg-blue-50 hover:bg-blue-100",
          ].join(" ")}
          type="button"
        >
          <Menu className="w-5 h-5 text-blue-600" />
        </button>

        <div
          className={[
            "hidden md:flex items-center gap-2 rounded-xl px-4 py-2 w-full max-w-md border",
            isDark
              ? "bg-slate-900 border-slate-800"
              : "bg-slate-100 border-slate-200",
          ].join(" ")}
        >
          <Search
            className={[
              "w-4 h-4",
              isDark ? "text-slate-400" : "text-slate-500",
            ].join(" ")}
          />
          <input
            className={[
              "bg-transparent outline-none text-sm w-full",
              isDark
                ? "text-slate-200 placeholder:text-slate-500"
                : "text-slate-700 placeholder:text-slate-500",
            ].join(" ")}
            placeholder="Search analytics..."
          />
        </div>
      </div>

      <div className="flex items-center gap-3 relative" ref={panelRef}>
        <button
          onClick={() => {
            setShowNotifications((v) => !v);
            setShowProfileMenu(false);
          }}
          className={[
            "relative p-2 rounded-lg transition",
            isDark
              ? "bg-slate-900 hover:bg-slate-800"
              : "bg-blue-50 hover:bg-blue-100",
          ].join(" ")}
          type="button"
        >
          <Bell className="w-5 h-5 text-blue-600" />
          {unreadCount > 0 && (
            <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-red-500 text-white text-[10px] flex items-center justify-center font-semibold">
              {unreadCount}
            </span>
          )}
        </button>

        {showNotifications && (
          <div
            className={[
              "absolute right-14 top-12 w-80 border rounded-2xl shadow-xl overflow-hidden",
              isDark
                ? "bg-slate-950 border-slate-800"
                : "bg-white border-slate-200",
            ].join(" ")}
          >
            <div
              className={[
                "px-4 py-3 border-b flex items-center justify-between",
                isDark ? "border-slate-800" : "border-slate-200",
              ].join(" ")}
            >
              <div>
                <h3
                  className={[
                    "text-sm font-semibold",
                    isDark ? "text-slate-100" : "text-slate-900",
                  ].join(" ")}
                >
                  Notifications
                </h3>
                <p
                  className={[
                    "text-xs",
                    isDark ? "text-slate-400" : "text-slate-500",
                  ].join(" ")}
                >
                  {unreadCount} new update{unreadCount === 1 ? "" : "s"}
                </p>
              </div>

              <button
                onClick={() => setShowNotifications(false)}
                className={[
                  "p-1 rounded-lg transition",
                  isDark ? "hover:bg-slate-900" : "hover:bg-slate-100",
                ].join(" ")}
                type="button"
              >
                <X
                  className={[
                    "w-4 h-4",
                    isDark ? "text-slate-400" : "text-slate-500",
                  ].join(" ")}
                />
              </button>
            </div>

            <div className="max-h-96 overflow-y-auto">
              {notifications.map((item) => (
                <div
                  key={item.id}
                  className={[
                    "px-4 py-3 border-b last:border-b-0 transition",
                    isDark
                      ? "border-slate-900 hover:bg-slate-900"
                      : "border-slate-100 hover:bg-slate-50",
                  ].join(" ")}
                >
                  <div className="flex items-start gap-3">
                    {getIcon(item.type)}
                    <div className="min-w-0">
                      <p
                        className={[
                          "text-sm font-semibold",
                          isDark ? "text-slate-100" : "text-slate-900",
                        ].join(" ")}
                      >
                        {item.title}
                      </p>
                      <p
                        className={[
                          "text-sm mt-1",
                          isDark ? "text-slate-300" : "text-slate-600",
                        ].join(" ")}
                      >
                        {item.message}
                      </p>
                      <p
                        className={[
                          "text-xs mt-2",
                          isDark ? "text-slate-500" : "text-slate-400",
                        ].join(" ")}
                      >
                        {item.time}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <Link
          to="/settings"
          className={[
            "p-2 rounded-lg transition",
            isDark
              ? "bg-slate-900 hover:bg-slate-800"
              : "bg-blue-50 hover:bg-blue-100",
          ].join(" ")}
        >
          <Settings className="w-5 h-5 text-blue-600" />
        </Link>

        <button
          type="button"
          onClick={() => {
            setShowProfileMenu((v) => !v);
            setShowNotifications(false);
          }}
          className="w-10 h-10 rounded-xl bg-blue-600 text-white font-semibold flex items-center justify-center"
        >
          {initials}
        </button>

        {showProfileMenu && (
          <div
            className={[
              "absolute right-0 top-12 w-64 border rounded-2xl shadow-xl overflow-hidden",
              isDark
                ? "bg-slate-950 border-slate-800"
                : "bg-white border-slate-200",
            ].join(" ")}
          >
            <div className={["p-4 border-b", isDark ? "border-slate-800" : "border-slate-200"].join(" ")}>
              <p className={["font-semibold", isDark ? "text-slate-100" : "text-slate-900"].join(" ")}>
                {user?.fullName || "Analytics User"}
              </p>
              <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-slate-500"].join(" ")}>
                {user?.email || "user@example.com"}
              </p>
            </div>

            <div className="p-2">
              <Link
                to="/settings"
                className={[
                  "w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition",
                  isDark
                    ? "text-slate-200 hover:bg-slate-900"
                    : "text-gray-700 hover:bg-gray-50",
                ].join(" ")}
                onClick={() => setShowProfileMenu(false)}
              >
                <User className="w-4 h-4" />
                Profile & Settings
              </Link>

              <button
                type="button"
                onClick={handleLogout}
                className={[
                  "w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition",
                  isDark
                    ? "text-red-400 hover:bg-slate-900"
                    : "text-red-600 hover:bg-red-50",
                ].join(" ")}
              >
                <LogOut className="w-4 h-4" />
                Logout
              </button>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}