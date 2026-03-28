import { useMemo, useState } from "react";
import { BarChart3, LineChart as LineChartIcon } from "lucide-react";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useTheme } from "../context/ThemeContext.jsx";

export default function RevenueChart({ data }) {
  const { isDark } = useTheme();
  const [chartType, setChartType] = useState("line");

  const chartData = useMemo(
    () =>
      (data || []).map((d) => ({
        month: d.month,
        revenue: Number(d.revenue),
      })),
    [data]
  );

  const chartButtonClass = (type) =>
    [
      "inline-flex items-center gap-2 px-3 py-2 text-sm rounded-lg border transition",
      chartType === type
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
    <div
      className={[
        "border rounded-xl p-6",
        isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
      ].join(" ")}
    >
      <div className="mb-6 flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h3 className={["text-lg font-bold", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
            Revenue Trends
          </h3>
          <p className={["text-sm mt-1", isDark ? "text-slate-400" : "text-gray-600"].join(" ")}>
            Monthly revenue
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setChartType("line")}
            className={chartButtonClass("line")}
          >
            <LineChartIcon className="w-4 h-4" />
            Line
          </button>

          <button
            type="button"
            onClick={() => setChartType("bar")}
            className={chartButtonClass("bar")}
          >
            <BarChart3 className="w-4 h-4" />
            Bar
          </button>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={320}>
        {chartType === "bar" ? (
          <BarChart
            data={chartData}
            margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
            <XAxis dataKey="month" stroke={axisStroke} />
            <YAxis stroke={axisStroke} />
            <Tooltip
              formatter={(value) => [
                `$${Number(value).toLocaleString(undefined, {
                  minimumFractionDigits: 2,
                  maximumFractionDigits: 2,
                })}`,
                "Revenue",
              ]}
              contentStyle={tooltipStyle}
            />
            <Bar dataKey="revenue" fill="#2563eb" radius={[8, 8, 0, 0]} />
          </BarChart>
        ) : (
          <LineChart
            data={chartData}
            margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
            <XAxis dataKey="month" stroke={axisStroke} />
            <YAxis stroke={axisStroke} />
            <Tooltip
              formatter={(value) => [
                `$${Number(value).toLocaleString(undefined, {
                  minimumFractionDigits: 2,
                  maximumFractionDigits: 2,
                })}`,
                "Revenue",
              ]}
              contentStyle={tooltipStyle}
            />
            <Line
              type="monotone"
              dataKey="revenue"
              stroke="#2563eb"
              strokeWidth={3}
              dot={{ fill: "#2563eb", r: 4 }}
            />
          </LineChart>
        )}
      </ResponsiveContainer>
    </div>
  );
}