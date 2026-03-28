import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axios from "axios";
import { BarChart3, LogIn, Mail, Lock } from "lucide-react";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function LoginPage() {
  const navigate = useNavigate();
  const { isDark } = useTheme();
  const { login } = useAuth();

  const [formData, setFormData] = useState({
    email: "",
    password: "",
  });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.email.trim() || !formData.password.trim()) {
      setError("Please enter your email and password.");
      return;
    }

    try {
      setIsLoading(true);
      setError("");

      const res = await axios.post("http://127.0.0.1:8000/auth/login", {
        email: formData.email.trim(),
        password: formData.password,
      });

      if (res.data?.status !== "ok") {
        setError(res.data?.message || "Login failed.");
        return;
      }

      login(res.data.token, res.data.user);
      navigate("/");
    } catch (err) {
      console.error("Login error:", err);
      setError(err?.response?.data?.message || "Login failed. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const inputClass = [
    "w-full pl-11 pr-4 py-3 border rounded-xl outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition",
    isDark
      ? "bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500"
      : "bg-white border-gray-300 text-gray-900 placeholder:text-gray-400",
  ].join(" ");

  return (
    <div
      className={[
        "min-h-screen flex items-center justify-center px-4",
        isDark
          ? "bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950"
          : "bg-gradient-to-br from-blue-50 to-white",
      ].join(" ")}
    >
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-blue-600 mb-4">
            <BarChart3 className="w-7 h-7 text-white" />
          </div>
          <h1
            className={[
              "text-3xl font-bold mb-2",
              isDark ? "text-slate-100" : "text-gray-900",
            ].join(" ")}
          >
            Analytics Pro
          </h1>
          <p className={isDark ? "text-slate-400" : "text-gray-600"}>
            Sign in to continue to your dashboard
          </p>
        </div>

        <div
          className={[
            "rounded-2xl shadow-xl p-8 space-y-6 border",
            isDark
              ? "bg-slate-950 border-slate-800"
              : "bg-white border-gray-200",
          ].join(" ")}
        >
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label
                className={[
                  "block text-sm font-medium mb-2",
                  isDark ? "text-slate-200" : "text-gray-700",
                ].join(" ")}
              >
                Email
              </label>
              <div className="relative">
                <Mail
                  className={[
                    "absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5",
                    isDark ? "text-slate-500" : "text-gray-400",
                  ].join(" ")}
                />
                <input
                  type="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  className={inputClass}
                  placeholder="you@example.com"
                />
              </div>
            </div>

            <div>
              <label
                className={[
                  "block text-sm font-medium mb-2",
                  isDark ? "text-slate-200" : "text-gray-700",
                ].join(" ")}
              >
                Password
              </label>
              <div className="relative">
                <Lock
                  className={[
                    "absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5",
                    isDark ? "text-slate-500" : "text-gray-400",
                  ].join(" ")}
                />
                <input
                  type="password"
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  className={inputClass}
                  placeholder="••••••••"
                />
              </div>
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 rounded-xl p-3">
                <p className="text-sm text-red-700">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full inline-flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-medium py-3 px-4 rounded-xl transition duration-200"
            >
              <LogIn className="w-4 h-4" />
              {isLoading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="text-center">
            <p
              className={[
                "text-sm",
                isDark ? "text-slate-400" : "text-gray-600",
              ].join(" ")}
            >
              Don&apos;t have an account?{" "}
              <Link
                to="/auth/register"
                className="text-blue-600 hover:text-blue-700 font-medium"
              >
                Create one
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}