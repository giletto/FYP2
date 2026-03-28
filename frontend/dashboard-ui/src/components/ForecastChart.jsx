import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import {
  RefreshCw,
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
  BarChart3,
  LineChart as LineChartIcon,
} from "lucide-react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function ForecastChart() {
  const { isDark } = useTheme();
  const { token } = useAuth();

  const [data, setData] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [explanation, setExplanation] = useState("");
  const [summary, setSummary] = useState(null);
  const [days, setDays] = useState(7);
  const [chartType, setChartType] = useState("bar");

  const fetchForecast = async (selectedDays = days) => {
    try {
      setLoading(true);
      setError("");
      setExplanation("");
      setSummary(null);

      const res = await axios.post(
        "http://127.0.0.1:8000/forecast/sales",
        {
          days: selectedDays,
        },
        {
          headers: {
            "X-Auth-Token": token,
          },
        }
      );

      const payload = res.data?.forecast;

      if (!payload || payload.status !== "ok") {
        setError(payload?.message || "Failed to load forecast.");
        setData([]);
        return;
      }

      const formatted = payload.forecast.map((item) => ({
        date: item.ds,
        shortDate: new Date(item.ds).toLocaleDateString("en-GB", {
          day: "2-digit",
          month: "short",
        }),
        revenue: Number(item.yhat),
      }));

      setData(formatted);
      setExplanation(payload.explanation || "");
      setSummary(payload.summary || null);
    } catch (err) {
      console.error("Forecast API error:", err);
      setError(
        err?.response?.data?.forecast?.message || "Failed to load forecast."
      );
      setData([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!token) return;
    fetchForecast(days);
  }, [days, token]);

  const stats = useMemo(() => {
    if (summary) {
      return {
        total: summary.total_revenue || 0,
        highest: summary.highest_value || 0,
        lowest: summary.lowest_value || 0,
        highestDate: summary.highest_day || "-",
        lowestDate: summary.lowest_day || "-",
        avgDaily: summary.avg_daily_revenue || 0,
        trend: summary.trend || "stable",
        growthPercent: summary.growth_percent || 0,
      };
    }

    if (!data.length) {
      return {
        total: 0,
        highest: 0,
        lowest: 0,
        highestDate: "-",
        lowestDate: "-",
        avgDaily: 0,
        trend: "stable",
        growthPercent: 0,
      };
    }

    const revenues = data.map((item) => item.revenue);
    const highestItem = data.reduce((max, item) =>
      item.revenue > max.revenue ? item : max
    );
    const lowestItem = data.reduce((min, item) =>
      item.revenue < min.revenue ? item : min
    );

    const start = revenues[0];
    const end = revenues[revenues.length - 1];
    const growthPercent = start !== 0 ? ((end - start) / start) * 100 : 0;

    return {
      total: revenues.reduce((sum, value) => sum + value, 0),
      highest: highestItem.revenue,
      lowest: lowestItem.revenue,
      highestDate: highestItem.date,
      lowestDate: lowestItem.date,
      avgDaily: revenues.reduce((sum, value) => sum + value, 0) / revenues.length,
      trend: end > start ? "increasing" : end < start ? "decreasing" : "stable",
      growthPercent,
    };
  }, [data, summary]);

  const panelClass = [
    "border rounded-xl",
    isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
  ].join(" ");

  const cardClass = [
    "border rounded-xl p-5",
    isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
  ].join(" ");

  const chartButtonClass = (type) =>
    [
      "inline-flex items-center gap-2 px-3 py-2 text-sm rounded-lg border transition",
      chartType === type
        ? "bg-blue-50 text-blue-700 border-blue-200"
        : isDark
        ? "bg-slate-900 text-slate-300 border-slate-700 hover:bg-slate-800"
        : "bg-white text-gray-700 border-gray-300 hover:bg-gray-50",
    ].join(" ");

  const rangeButtonClass = (value) =>
    [
      "px-3 py-2 text-sm rounded-lg border transition",
      days === value
        ? "bg-blue-50 text-blue-700 border-blue-200"
        : isDark
        ? "bg-slate-900 text-slate-300 border-slate-700 hover:bg-slate-800"
        : "bg-white text-gray-700 border-gray-300 hover:bg-gray-50",
    ].join(" ");

  const axisStroke = isDark ? "#94a3b8" : "#9ca3af";
  const gridStroke = isDark ? "#1e293b" : "#f0f0f0";
  const tooltipStyle = {
    backgroundColor: isDark ? "#020617" : "#fff",
    border: `1px solid ${isDark ? "#334155" : "#e5e7eb"}`,
    borderRadius: "8px",
    color: isDark ? "#e2e8f0" : "#111827",
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className={cardClass}>
          <div className="flex items-center justify-between mb-2">
            <p className={["text-sm", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
              {days}-Day Forecast
            </p>
            <TrendingUp className="w-5 h-5 text-blue-600" />
          </div>
          <h3 className={["text-2xl font-bold", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
            ${Number(stats.total).toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </h3>
          <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
            Predicted total revenue
          </p>
        </div>

        <div className={cardClass}>
          <div className="flex items-center justify-between mb-2">
            <p className={["text-sm", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
              Highest Day
            </p>
            <ArrowUpRight className="w-5 h-5 text-green-600" />
          </div>
          <h3 className={["text-2xl font-bold", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
            ${Number(stats.highest).toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </h3>
          <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
            {stats.highestDate}
          </p>
        </div>

        <div className={cardClass}>
          <div className="flex items-center justify-between mb-2">
            <p className={["text-sm", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
              Lowest Day
            </p>
            <ArrowDownRight className="w-5 h-5 text-orange-500" />
          </div>
          <h3 className={["text-2xl font-bold", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
            ${Number(stats.lowest).toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </h3>
          <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
            {stats.lowestDate}
          </p>
        </div>

        <div className={cardClass}>
          <div className="flex items-center justify-between mb-2">
            <p className={["text-sm", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
              Average Daily
            </p>
            <TrendingUp className="w-5 h-5 text-indigo-600" />
          </div>
          <h3 className={["text-2xl font-bold", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
            ${Number(stats.avgDaily).toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </h3>
          <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
            {stats.trend} ({Number(stats.growthPercent).toFixed(2)}%)
          </p>
        </div>
      </div>

      <div className={`${panelClass} p-6`}>
        <div className="mb-6 flex items-start justify-between gap-4 flex-wrap">
          <div>
            <h3 className={["text-lg font-bold", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
              AI Forecast
            </h3>
            <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-gray-600"].join(" ")}>
              Predicted revenue for the selected forecast window
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => fetchForecast(days)}
              type="button"
              className={[
                "inline-flex items-center gap-2 px-3 py-2 text-sm border rounded-lg transition",
                isDark
                  ? "bg-slate-900 border-slate-700 text-slate-200 hover:bg-slate-800"
                  : "bg-white border-gray-300 text-gray-900 hover:bg-gray-50",
              ].join(" ")}
            >
              <RefreshCw className="w-4 h-4 text-blue-600" />
              Refresh
            </button>

            <button
              type="button"
              onClick={() => setChartType("bar")}
              className={chartButtonClass("bar")}
            >
              <BarChart3 className="w-4 h-4" />
              Bar
            </button>

            <button
              type="button"
              onClick={() => setChartType("line")}
              className={chartButtonClass("line")}
            >
              <LineChartIcon className="w-4 h-4" />
              Line
            </button>
          </div>
        </div>

        <div className="mb-6 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setDays(7)}
            className={rangeButtonClass(7)}
          >
            7 Days
          </button>
          <button
            type="button"
            onClick={() => setDays(14)}
            className={rangeButtonClass(14)}
          >
            14 Days
          </button>
          <button
            type="button"
            onClick={() => setDays(30)}
            className={rangeButtonClass(30)}
          >
            30 Days
          </button>
        </div>

        {error ? (
          <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
            {error}
          </div>
        ) : loading ? (
          <p className={["text-sm", isDark ? "text-slate-400" : "text-gray-500"].join(" ")}>
            Loading forecast...
          </p>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={320}>
              {chartType === "line" ? (
                <LineChart
                  data={data}
                  margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                  <XAxis dataKey="shortDate" stroke={axisStroke} />
                  <YAxis stroke={axisStroke} />
                  <Tooltip
                    formatter={(value) => [
                      `$${Number(value).toLocaleString(undefined, {
                        minimumFractionDigits: 2,
                        maximumFractionDigits: 2,
                      })}`,
                      "Revenue",
                    ]}
                    labelFormatter={(label, payload) =>
                      payload?.[0]?.payload?.date || label
                    }
                    contentStyle={tooltipStyle}
                  />
                  <Line
                    type="monotone"
                    dataKey="revenue"
                    stroke="#2563eb"
                    strokeWidth={3}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              ) : (
                <BarChart
                  data={data}
                  margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                  <XAxis dataKey="shortDate" stroke={axisStroke} />
                  <YAxis stroke={axisStroke} />
                  <Tooltip
                    formatter={(value) => [
                      `$${Number(value).toLocaleString(undefined, {
                        minimumFractionDigits: 2,
                        maximumFractionDigits: 2,
                      })}`,
                      "Revenue",
                    ]}
                    labelFormatter={(label, payload) =>
                      payload?.[0]?.payload?.date || label
                    }
                    contentStyle={tooltipStyle}
                  />
                  <Bar dataKey="revenue" fill="#2563eb" radius={[8, 8, 0, 0]} />
                </BarChart>
              )}
            </ResponsiveContainer>

            <div className="mt-6 bg-blue-50 border border-blue-200 rounded-xl p-4">
              <h4 className="text-sm font-semibold text-blue-900 mb-2">
                Forecast Explanation
              </h4>
              <p className="text-sm text-blue-800 whitespace-pre-line">
                {explanation ||
                  "The forecast is generated from historical revenue patterns using the Prophet time-series model."}
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}