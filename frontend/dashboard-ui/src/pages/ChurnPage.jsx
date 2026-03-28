import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import Sidebar from "../components/Sidebar.jsx";
import TopNav from "../components/TopNav.jsx";
import AIAssistant from "../components/AIAssistant.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import {
  RefreshCw,
  AlertTriangle,
  Users,
  ShieldAlert,
  ShieldCheck,
  BarChart3,
  LineChart as LineChartIcon,
  PieChart as PieChartIcon,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

export default function ChurnPage() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const { isDark } = useTheme();
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const [riskChartType, setRiskChartType] = useState("pie");
  const [topCustomerChartType, setTopCustomerChartType] = useState("bar");

  const PIE_COLORS = ["#dc2626", "#f59e0b", "#16a34a"];

  const fetchChurn = async () => {
    try {
      setLoading(true);
      setError("");

      const res = await axios.get(
        `http://127.0.0.1:8000/churn/predict?t=${Date.now()}`,
        {
          headers: {
            "X-Auth-Token": token,
          },
        }
      );
      const payload = res.data?.customers || res.data;

      if (!payload || payload.status !== "ok") {
        setError(payload?.message || "Failed to load churn predictions.");
        setData(null);
        return;
      }

      setData(payload);
    } catch (err) {
      console.error("Churn API error:", err);
      setError(
        err?.response?.data?.customers?.message ||
          "Failed to load churn predictions."
      );
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!token) return;
    fetchChurn();
  }, [token]);

  const metrics = useMemo(() => {
    if (!data) {
      return {
        churnRate: 0,
        highRisk: 0,
        atRisk: 0,
        lowRisk: 0,
        topChartData: [],
        riskSegmentationData: [],
        tableRows: [],
      };
    }

    const all = Array.isArray(data.predictions) ? data.predictions : [];
    const threshold = Number(data.threshold ?? 0.6);

    const churnRate =
      data.total_customers > 0
        ? (data.predicted_churn_count / data.total_customers) * 100
        : 0;

    const highRisk = all.filter((c) => Number(c.churn_probability) >= 0.8).length;
    const atRisk = all.filter(
      (c) =>
        Number(c.churn_probability) >= threshold &&
        Number(c.churn_probability) < 0.8
    ).length;
    const lowRisk = all.filter(
      (c) => Number(c.churn_probability) < threshold
    ).length;

    const topChartData = (data.top_10_risky_customers || []).map((c) => ({
      customer: c.customer_id,
      probability: Number((Number(c.churn_probability || 0) * 100).toFixed(1)),
    }));

    const riskSegmentationData = [
      { name: "High Risk", value: highRisk },
      { name: "At Risk", value: atRisk },
      { name: "Low Risk", value: lowRisk },
    ];

    return {
      churnRate,
      highRisk,
      atRisk,
      lowRisk,
      topChartData,
      riskSegmentationData,
      tableRows: data.top_10_risky_customers || [],
    };
  }, [data]);

  const toggleBtnClass = (active) =>
    [
      "inline-flex items-center gap-2 px-3 py-2 text-sm rounded-lg border transition",
      active
        ? "bg-blue-50 text-blue-700 border-blue-200"
        : isDark
        ? "bg-slate-950 text-slate-300 border-slate-700 hover:bg-slate-900"
        : "bg-white text-gray-700 border-gray-300 hover:bg-gray-50",
    ].join(" ");

  const panelClass = [
    "border rounded-xl",
    isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
  ].join(" ");

  const textMain = isDark ? "text-slate-100" : "text-gray-900";
  const textSub = isDark ? "text-slate-400" : "text-gray-500";
  const axisStroke = isDark ? "#94a3b8" : "#9ca3af";
  const gridStroke = isDark ? "#1e293b" : "#f0f0f0";

  const tooltipStyle = {
    backgroundColor: isDark ? "#020617" : "#fff",
    border: `1px solid ${isDark ? "#334155" : "#e5e7eb"}`,
    borderRadius: "8px",
    color: isDark ? "#e2e8f0" : "#111827",
  };

  const hasRiskChartData = metrics.riskSegmentationData.some(
    (item) => item.value > 0
  );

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
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div>
                <h1 className={`text-3xl font-bold ${textMain}`}>
                  Customer Churn
                </h1>
                <p
                  className={`mt-1 ${
                    isDark ? "text-slate-400" : "text-gray-600"
                  }`}
                >
                  AI-powered churn prediction using RFM-based customer behavior.
                </p>
              </div>

              <button
                onClick={fetchChurn}
                type="button"
                className={[
                  "inline-flex items-center gap-2 px-3 py-2 text-sm border rounded-lg transition",
                  isDark
                    ? "bg-slate-950 border-slate-700 text-slate-200 hover:bg-slate-900"
                    : "bg-white border-gray-300 text-gray-900 hover:bg-gray-50",
                ].join(" ")}
              >
                <RefreshCw className="w-4 h-4 text-blue-600" />
                Refresh Predictions
              </button>
            </div>

            {error && (
              <div className="text-red-600 bg-red-50 border border-red-200 p-3 rounded-lg">
                {error}
              </div>
            )}

            {loading ? (
              <p className={textSub}>Loading churn predictions...</p>
            ) : !data ? (
              <div className={`${panelClass} p-6 ${textSub}`}>
                No churn data available.
              </div>
            ) : (
              <>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-2">
                      <p className={`text-sm ${textSub}`}>Total Customers</p>
                      <Users className="w-5 h-5 text-blue-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      {data.total_customers}
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      Customers evaluated by the model
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-2">
                      <p className={`text-sm ${textSub}`}>Predicted Churn</p>
                      <AlertTriangle className="w-5 h-5 text-red-600" />
                    </div>
                    <h3 className="text-2xl font-bold text-red-600">
                      {data.predicted_churn_count}
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      Customers above threshold{" "}
                      {Number(data.threshold || 0).toFixed(2)}
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-2">
                      <p className={`text-sm ${textSub}`}>Churn Rate</p>
                      <ShieldAlert className="w-5 h-5 text-orange-500" />
                    </div>
                    <h3 className="text-2xl font-bold text-orange-600">
                      {metrics.churnRate.toFixed(1)}%
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      Predicted percentage of at-risk customers
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className={`${panelClass} p-5`}>
                    <p className={`text-sm ${textSub}`}>High Risk</p>
                    <h3 className="text-2xl font-bold text-red-600 mt-2">
                      {metrics.highRisk}
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      Probability ≥ 80%
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <p className={`text-sm ${textSub}`}>At Risk</p>
                    <h3 className="text-2xl font-bold text-yellow-500 mt-2">
                      {metrics.atRisk}
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      Probability {Number(data.threshold || 0.6).toFixed(2)}–79%
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between">
                      <p className={`text-sm ${textSub}`}>Low Risk</p>
                      <ShieldCheck className="w-5 h-5 text-green-600" />
                    </div>
                    <h3 className="text-2xl font-bold text-green-600 mt-2">
                      {metrics.lowRisk}
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      Probability below {Number(data.threshold || 0.6).toFixed(2)}
                    </p>
                  </div>
                </div>

                <div className={`${panelClass} p-6`}>
                  <div className="flex items-start justify-between gap-4 flex-wrap mb-6">
                    <div>
                      <h3 className={`text-lg font-semibold mb-1 ${textMain}`}>
                        Risk Segmentation
                      </h3>
                      <p className={`text-sm ${textSub}`}>
                        Distribution of all customers by churn-risk level.
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setRiskChartType("pie")}
                        className={toggleBtnClass(riskChartType === "pie")}
                      >
                        <PieChartIcon className="w-4 h-4" />
                        Pie
                      </button>
                      <button
                        type="button"
                        onClick={() => setRiskChartType("bar")}
                        className={toggleBtnClass(riskChartType === "bar")}
                      >
                        <BarChart3 className="w-4 h-4" />
                        Bar
                      </button>
                    </div>
                  </div>

                  {hasRiskChartData ? (
                    <ResponsiveContainer width="100%" height={320}>
                      {riskChartType === "pie" ? (
                        <PieChart>
                          <Tooltip
                            formatter={(value) => [value, "Customers"]}
                            contentStyle={tooltipStyle}
                          />
                          <Legend />
                          <Pie
                            data={metrics.riskSegmentationData}
                            dataKey="value"
                            nameKey="name"
                            cx="50%"
                            cy="50%"
                            outerRadius={110}
                            label
                          >
                            {metrics.riskSegmentationData.map((entry, index) => (
                              <Cell
                                key={`cell-${index}`}
                                fill={PIE_COLORS[index % PIE_COLORS.length]}
                              />
                            ))}
                          </Pie>
                        </PieChart>
                      ) : (
                        <BarChart
                          data={metrics.riskSegmentationData}
                          margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
                        >
                          <CartesianGrid
                            strokeDasharray="3 3"
                            stroke={gridStroke}
                          />
                          <XAxis dataKey="name" stroke={axisStroke} />
                          <YAxis stroke={axisStroke} />
                          <Tooltip
                            formatter={(value) => [value, "Customers"]}
                            contentStyle={tooltipStyle}
                          />
                          <Bar
                            dataKey="value"
                            fill="#2563eb"
                            radius={[8, 8, 0, 0]}
                          />
                        </BarChart>
                      )}
                    </ResponsiveContainer>
                  ) : (
                    <div
                      className={`h-[320px] flex items-center justify-center ${textSub}`}
                    >
                      No risk segmentation data available.
                    </div>
                  )}
                </div>

                <div className={`${panelClass} p-6`}>
                  <div className="flex items-start justify-between gap-4 flex-wrap mb-6">
                    <div>
                      <h3 className={`text-lg font-semibold mb-1 ${textMain}`}>
                        Top 10 Customers Likely to Churn
                      </h3>
                      <p className={`text-sm ${textSub}`}>
                        This chart only shows the 10 highest-risk customers, not
                        the full customer base.
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setTopCustomerChartType("bar")}
                        className={toggleBtnClass(
                          topCustomerChartType === "bar"
                        )}
                      >
                        <BarChart3 className="w-4 h-4" />
                        Bar
                      </button>
                      <button
                        type="button"
                        onClick={() => setTopCustomerChartType("line")}
                        className={toggleBtnClass(
                          topCustomerChartType === "line"
                        )}
                      >
                        <LineChartIcon className="w-4 h-4" />
                        Line
                      </button>
                    </div>
                  </div>

                  <ResponsiveContainer width="100%" height={320}>
                    {topCustomerChartType === "line" ? (
                      <LineChart
                        data={metrics.topChartData}
                        margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke={gridStroke}
                        />
                        <XAxis dataKey="customer" stroke={axisStroke} />
                        <YAxis stroke={axisStroke} domain={[0, 100]} />
                        <Tooltip
                          formatter={(value) => [
                            `${value}%`,
                            "Churn Probability",
                          ]}
                          contentStyle={tooltipStyle}
                        />
                        <Line
                          type="monotone"
                          dataKey="probability"
                          stroke="#2563eb"
                          strokeWidth={3}
                          dot={{ r: 4 }}
                        />
                      </LineChart>
                    ) : (
                      <BarChart
                        data={metrics.topChartData}
                        margin={{ top: 5, right: 20, left: 0, bottom: 5 }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke={gridStroke}
                        />
                        <XAxis dataKey="customer" stroke={axisStroke} />
                        <YAxis stroke={axisStroke} domain={[0, 100]} />
                        <Tooltip
                          formatter={(value) => [
                            `${value}%`,
                            "Churn Probability",
                          ]}
                          contentStyle={tooltipStyle}
                        />
                        <Bar
                          dataKey="probability"
                          fill="#2563eb"
                          radius={[8, 8, 0, 0]}
                        />
                      </BarChart>
                    )}
                  </ResponsiveContainer>
                </div>

                <div className={`${panelClass} p-6`}>
                  <div className="mb-4">
                    <h3 className={`text-lg font-semibold ${textMain}`}>
                      Risk Table
                    </h3>
                    <p className={`text-sm mt-1 ${textSub}`}>
                      This table shows only the top 10 highest-risk customers.
                    </p>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-sm min-w-[760px]">
                      <thead
                        className={[
                          "text-left border-b",
                          isDark
                            ? "border-slate-800 text-slate-400"
                            : "border-gray-200 text-gray-500",
                        ].join(" ")}
                      >
                        <tr>
                          <th className="py-3 pr-4">Customer</th>
                          <th className="py-3 pr-4">Recency</th>
                          <th className="py-3 pr-4">Frequency</th>
                          <th className="py-3 pr-4">Monetary</th>
                          <th className="py-3 pr-4">Prediction</th>
                          <th className="py-3 pr-4">Probability</th>
                        </tr>
                      </thead>
                      <tbody>
                        {metrics.tableRows.map((c, i) => (
                          <tr
                            key={i}
                            className={[
                              "border-b",
                              isDark ? "border-slate-900" : "border-gray-100",
                            ].join(" ")}
                          >
                            <td className={`py-3 pr-4 font-medium ${textMain}`}>
                              {c.customer_id}
                            </td>
                            <td
                              className={`py-3 pr-4 ${
                                isDark ? "text-slate-300" : "text-gray-700"
                              }`}
                            >
                              {Number(c.recency ?? 0)}
                            </td>
                            <td
                              className={`py-3 pr-4 ${
                                isDark ? "text-slate-300" : "text-gray-700"
                              }`}
                            >
                              {Number(c.frequency ?? 0)}
                            </td>
                            <td
                              className={`py-3 pr-4 ${
                                isDark ? "text-slate-300" : "text-gray-700"
                              }`}
                            >
                              ${Number(c.monetary ?? 0).toLocaleString(undefined, {
                                minimumFractionDigits: 2,
                                maximumFractionDigits: 2,
                              })}
                            </td>
                            <td className="py-3 pr-4">
                              <span
                                className={[
                                  "inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium",
                                  Number(c.churn_prediction) === 1
                                    ? "bg-red-50 text-red-700"
                                    : "bg-green-50 text-green-700",
                                ].join(" ")}
                              >
                                {Number(c.churn_prediction) === 1
                                  ? "At Risk"
                                  : "Safe"}
                              </span>
                            </td>
                            <td className="py-3 pr-4 font-semibold text-red-600">
                              {(Number(c.churn_probability ?? 0) * 100).toFixed(
                                1
                              )}
                              %
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className={`mt-4 text-xs ${textSub}`}>
                    Churn predictions are based on recency, frequency, and
                    monetary behavior.
                  </div>
                </div>
              </>
            )}
          </div>
        </main>
      </div>

      <AIAssistant />
    </div>
  );
}