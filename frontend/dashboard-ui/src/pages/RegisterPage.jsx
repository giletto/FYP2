import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axios from "axios";
import { BarChart3, User, Mail, Lock, UserPlus } from "lucide-react";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function RegisterPage() {
  const navigate = useNavigate();
  const { isDark } = useTheme();
  const { login } = useAuth();

  const [formData, setFormData] = useState({
    fullName: "",
    email: "",
    password: "",
    confirmPassword: "",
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

    if (
      !formData.fullName.trim() ||
      !formData.email.trim() ||
      !formData.password.trim() ||
      !formData.confirmPassword.trim()
    ) {
      setError("Please complete all fields.");
      return;
    }

    if (formData.password !== formData.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (formData.password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    try {
      setIsLoading(true);
      setError("");

      const res = await axios.post("http://127.0.0.1:8000/auth/register", {
        fullName: formData.fullName.trim(),
        email: formData.email.trim(),
        password: formData.password,
      });

      if (res.data?.status !== "ok") {
        setError(res.data?.message || "Registration failed.");
        return;
      }

      login(res.data.token, res.data.user);
      navigate("/");
    } catch (err) {
      console.error("Register error:", err);
      setError(err?.response?.data?.message || "Registration failed. Please try again.");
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
            Create your account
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
                Full Name
              </label>
              <div className="relative">
                <User
                  className={[
                    "absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5",
                    isDark ? "text-slate-500" : "text-gray-400",
                  ].join(" ")}
                />
                <input
                  name="fullName"
                  value={formData.fullName}
                  onChange={handleChange}
                  placeholder="John Doe"
                  className={inputClass}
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
                Email Address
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
                  placeholder="you@example.com"
                  className={inputClass}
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
                  placeholder="••••••••"
                  className={inputClass}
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
                Confirm Password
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
                  name="confirmPassword"
                  value={formData.confirmPassword}
                  onChange={handleChange}
                  placeholder="••••••••"
                  className={inputClass}
                />
              </div>
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 rounded-xl p-3">
                <p className="text-sm text-red-700">{error}</p>
              </div>
            )}

            <label className="flex items-start">
              <input
                type="checkbox"
                className="rounded border-gray-300 mt-1"
                required
              />
              <span
                className={[
                  "ml-2 text-sm",
                  isDark ? "text-slate-400" : "text-gray-600",
                ].join(" ")}
              >
                I agree to the{" "}
                <span className="text-blue-600 hover:text-blue-700">
                  Terms of Service
                </span>{" "}
                and{" "}
                <span className="text-blue-600 hover:text-blue-700">
                  Privacy Policy
                </span>
              </span>
            </label>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full inline-flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-medium py-3 px-4 rounded-xl transition duration-200"
            >
              <UserPlus className="w-4 h-4" />
              {isLoading ? "Creating account..." : "Create Account"}
            </button>
          </form>

          <p
            className={[
              "text-center text-sm",
              isDark ? "text-slate-400" : "text-gray-600",
            ].join(" ")}
          >
            Already have an account?{" "}
            <Link
              to="/auth/login"
              className="text-blue-600 hover:text-blue-700 font-medium"
            >
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}