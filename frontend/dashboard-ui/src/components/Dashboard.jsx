import { useState, useEffect, useCallback, useMemo } from "react";
import axios from "axios";
import KpiCard from "./KpiCard.jsx";
import RevenueChart from "./RevenueChart.jsx";
import ForecastChart from "./ForecastChart.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import {
  TrendingUp,
  Users,
  ShoppingCart,
  RefreshCw,
  Upload,
  CheckCircle2,
  XCircle,
  Clock3,
  AlertCircle,
  Info,
  CalendarClock,
  FlaskConical,
} from "lucide-react";

export default function Dashboard() {
  const { isDark } = useTheme();
  const { token } = useAuth();

  const [months, setMonths] = useState(12);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshingData, setRefreshingData] = useState(false);
  const [error, setError] = useState("");

  const [evaluation, setEvaluation] = useState(null);
  const [evaluationLoading, setEvaluationLoading] = useState(true);
  const [refreshingEvaluation, setRefreshingEvaluation] = useState(false);
  const [evaluationError, setEvaluationError] = useState("");
  const [evaluationLastChecked, setEvaluationLastChecked] = useState(null);

  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [uploadError, setUploadError] = useState("");
  const [validationReport, setValidationReport] = useState(null);

  const pageBg = isDark ? "bg-slate-900" : "bg-slate-50";
  const panelClass = isDark
    ? "bg-slate-950 border border-slate-800 rounded-xl"
    : "bg-white border border-gray-200 rounded-xl";
  const softPanelClass = isDark
    ? "bg-slate-900 border border-slate-800 rounded-xl"
    : "bg-gray-50 border border-gray-200 rounded-xl";
  const textMain = isDark ? "text-slate-100" : "text-gray-900";
  const textSub = isDark ? "text-slate-400" : "text-gray-600";
  const mutedText = isDark ? "text-slate-500" : "text-gray-500";
  const inputClass = isDark
    ? "border border-slate-700 bg-slate-900 text-slate-100 rounded-lg px-3 py-2 text-sm"
    : "border border-gray-300 bg-white text-gray-900 rounded-lg px-3 py-2 text-sm";

  const fetchOverview = useCallback(
    async (targetMonths = months, silent = false) => {
      try {
        if (silent) {
          setRefreshingData(true);
        } else {
          setLoading(true);
        }

        setError("");

        const res = await axios.get(
          `http://127.0.0.1:8000/analytics/overview?months=${targetMonths}&t=${Date.now()}`,
          {
            headers: {
              "X-Auth-Token": token,
            },
          }
        );

        const payload = res.data;
        setData(payload);

        if (payload.status === "error") {
          setError(payload.message || "Failed to load dashboard data.");
        } else {
          setError("");
        }

        if (payload.available_months?.length) {
          const limitedMonths = payload.available_months
            .filter((m) => m <= 36)
            .sort((a, b) => a - b);

          if (limitedMonths.length && !limitedMonths.includes(targetMonths)) {
            const fallback = limitedMonths[limitedMonths.length - 1];
            if (fallback !== months) {
              setMonths(fallback);
            }
          }
        }
      } catch (err) {
        console.error("Dashboard fetch failed:", err);
        setError(
          err?.response?.data?.message || "Failed to load dashboard data."
        );
        setData(null);
      } finally {
        setLoading(false);
        setRefreshingData(false);
      }
    },
    [months, token]
  );

  const fetchEvaluation = useCallback(
    async (silent = false) => {
      try {
        if (silent) {
          setRefreshingEvaluation(true);
        } else {
          setEvaluationLoading(true);
        }

        setEvaluationError("");

        const res = await axios.get(
          `http://127.0.0.1:8000/analytics/evaluation?t=${Date.now()}`,
          {
            headers: {
              "X-Auth-Token": token,
            },
          }
        );

        setEvaluation(res.data);
        setEvaluationLastChecked(new Date());
      } catch (err) {
        console.error("Evaluation fetch failed:", err);
        setEvaluationError(
          err?.response?.data?.message || "Failed to load evaluation metrics."
        );
        setEvaluation(null);
      } finally {
        setEvaluationLoading(false);
        setRefreshingEvaluation(false);
      }
    },
    [token]
  );

  useEffect(() => {
    if (!token) return;
    fetchOverview(months);
  }, [months, fetchOverview, token]);

  useEffect(() => {
    if (!token) return;
    fetchEvaluation();
  }, [fetchEvaluation, token]);

  const handleUpload = async (e) => {
    e.preventDefault();

    if (!file) {
      setUploadError("Please choose a CSV file first.");
      setUploadMessage("");
      setValidationReport(null);
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setUploading(true);
      setUploadError("");
      setUploadMessage("");
      setValidationReport(null);

      const res = await axios.post(
        "http://127.0.0.1:8000/upload/csv",
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
            "X-Auth-Token": token,
          },
        }
      );

      const payload = res.data;

      if (payload.status === "error") {
        setUploadError(payload.message || "Upload failed.");
        setUploadMessage("");
        setValidationReport(payload.validation || null);
        return;
      }

      setUploadMessage(payload.message || "CSV uploaded successfully.");
      setValidationReport(payload.validation || null);
      setFile(null);

      await fetchOverview(months, true);
      await fetchEvaluation(true);
    } catch (err) {
      console.error("Upload failed:", err);
      const payload = err?.response?.data;
      setUploadError(payload?.message || "Upload failed. Please try again.");
      setUploadMessage("");
      setValidationReport(payload?.validation || null);
    } finally {
      setUploading(false);
    }
  };

  const availableMonths = useMemo(() => {
    const raw = data?.available_months || [1];
    return raw.filter((m) => m <= 36).sort((a, b) => a - b);
  }, [data]);

  if (loading && !data) {
    return (
      <div className={`${pageBg} p-6`}>
        <p className={textSub}>Loading dashboard...</p>
      </div>
    );
  }

  const safeData = data || {
    available_months: [1],
    kpis: {
      total_revenue: 0,
      sales_growth: 0,
      active_customers: 0,
      total_orders: 0,
      revenue_change: 0,
      customer_change: 0,
      order_change: 0,
    },
    monthly_revenue: [],
  };

  const kpiData = [
    {
      title: "Total Revenue",
      value: `$${Number(safeData.kpis.total_revenue).toLocaleString()}`,
      change: `${Number(safeData.kpis.revenue_change).toFixed(2)}%`,
      isPositive: safeData.kpis.revenue_change >= 0,
      icon: TrendingUp,
    },
    {
      title: "Sales Growth",
      value: `${Number(safeData.kpis.sales_growth).toFixed(2)}%`,
      change: `${Number(safeData.kpis.sales_growth).toFixed(2)}%`,
      isPositive: safeData.kpis.sales_growth >= 0,
      icon: TrendingUp,
    },
    {
      title: "Active Customers",
      value: Number(safeData.kpis.active_customers).toLocaleString(),
      change: `${Number(safeData.kpis.customer_change).toFixed(2)}%`,
      isPositive: safeData.kpis.customer_change >= 0,
      icon: Users,
    },
    {
      title: "Total Orders",
      value: Number(safeData.kpis.total_orders).toLocaleString(),
      change: `${Number(safeData.kpis.order_change).toFixed(2)}%`,
      isPositive: safeData.kpis.order_change >= 0,
      icon: ShoppingCart,
    },
  ];

  const metrics = evaluation?.metrics || {};
  const forecastMetric = metrics.forecast;
  const churnMetric = metrics.churn;
  const responseMetric = metrics.response_time;
  const susMetric = metrics.sus;

  const measurableMet = evaluation?.summary?.measurable_targets_met ?? 0;
  const measurableTotal = evaluation?.summary?.measurable_targets_total ?? 0;

  const renderStatusBadge = (metric) => {
    if (!metric) return null;

    if (metric.status === "pending") {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-yellow-50 text-yellow-700 border border-yellow-200 px-2.5 py-1 text-xs font-medium">
          <Clock3 className="w-3.5 h-3.5" />
          Awaiting Data
        </span>
      );
    }

    if (metric.status === "ok" && metric.met_target) {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-green-50 text-green-700 border border-green-200 px-2.5 py-1 text-xs font-medium">
          <CheckCircle2 className="w-3.5 h-3.5" />
          Benchmark Reached
        </span>
      );
    }

    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 text-orange-700 border border-orange-200 px-2.5 py-1 text-xs font-medium">
        <AlertCircle className="w-3.5 h-3.5" />
        Review Recommended
      </span>
    );
  };

  const renderEvalCard = (title, metric, accentClass = "text-blue-600") => {
    return (
      <div className={`${panelClass} p-5`}>
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className={`text-sm ${textSub}`}>{title}</p>
            <h3 className={`text-2xl font-bold mt-2 ${accentClass}`}>
              {metric?.value_display || "N/A"}
            </h3>
            <p className={`text-xs mt-2 ${textSub}`}>
              Target: {metric?.target || "N/A"}
            </p>
          </div>
          {renderStatusBadge(metric)}
        </div>

        <p className={`text-sm mt-4 min-h-[56px] ${textSub}`}>
          {metric?.message || "No evaluation data available."}
        </p>
      </div>
    );
  };

  const overallBadge =
    evaluation?.overall_status === "passed" ? (
      <div className="inline-flex items-center gap-2 rounded-full bg-green-50 text-green-700 border border-green-200 px-4 py-2 text-sm font-semibold">
        <CheckCircle2 className="w-4 h-4" />
        Proposal Benchmarks Achieved
      </div>
    ) : evaluation?.overall_status === "partial" ? (
      <div className="inline-flex items-center gap-2 rounded-full bg-yellow-50 text-yellow-700 border border-yellow-200 px-4 py-2 text-sm font-semibold">
        <AlertCircle className="w-4 h-4" />
        Partially Achieved
      </div>
    ) : (
      <div className="inline-flex items-center gap-2 rounded-full bg-orange-50 text-orange-700 border border-orange-200 px-4 py-2 text-sm font-semibold">
        <FlaskConical className="w-4 h-4" />
        Under Review
      </div>
    );

  return (
    <div className={`w-full p-6 md:p-8 space-y-8 ${pageBg}`}>
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className={`text-3xl font-bold ${textMain}`}>Dashboard</h1>
          <p className={`mt-1 ${textSub}`}>Business performance overview</p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <select
            value={months}
            onChange={(e) => setMonths(Number(e.target.value))}
            className={inputClass}
          >
            {availableMonths.map((m) => (
              <option key={m} value={m}>
                {m}M
              </option>
            ))}
          </select>

          <button
            onClick={() => fetchOverview(months, true)}
            className={[
              "flex items-center gap-2 border rounded-lg px-3 py-2 text-sm transition",
              isDark
                ? "border-slate-700 bg-slate-950 text-slate-100 hover:bg-slate-900"
                : "border-gray-300 bg-white text-gray-900 hover:bg-gray-50",
            ].join(" ")}
            type="button"
            disabled={refreshingData}
          >
            <RefreshCw
              className={`w-4 h-4 text-blue-600 ${
                refreshingData ? "animate-spin" : ""
              }`}
            />
            {refreshingData ? "Refreshing..." : "Refresh Data"}
          </button>

          <button
            onClick={() => fetchEvaluation(true)}
            className={[
              "flex items-center gap-2 border rounded-lg px-3 py-2 text-sm transition",
              isDark
                ? "border-slate-700 bg-slate-950 text-slate-100 hover:bg-slate-900"
                : "border-gray-300 bg-white text-gray-900 hover:bg-gray-50",
            ].join(" ")}
            type="button"
            disabled={refreshingEvaluation}
          >
            <RefreshCw
              className={`w-4 h-4 text-emerald-600 ${
                refreshingEvaluation ? "animate-spin" : ""
              }`}
            />
            {refreshingEvaluation ? "Refreshing..." : "Refresh Evaluation"}
          </button>
        </div>
      </div>

      <div className={`${panelClass} p-6`}>
        <div className="flex items-center gap-2 mb-3">
          <Upload className="w-5 h-5 text-blue-600" />
          <h2 className={`text-lg font-semibold ${textMain}`}>Upload Dataset</h2>
        </div>
        <p className={`text-sm mb-4 ${textSub}`}>
          Upload a CSV file to replace the current transactions dataset. The
          system will validate and clean it before saving.
        </p>

        <form
          onSubmit={handleUpload}
          className="flex flex-col md:flex-row gap-3 md:items-center"
        >
          <input
            type="file"
            accept=".csv"
            onChange={(e) => setFile(e.target.files[0])}
            className={inputClass}
          />

          <button
            type="submit"
            disabled={uploading}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition disabled:opacity-50"
          >
            {uploading ? "Uploading..." : "Upload CSV"}
          </button>
        </form>

        {uploadMessage && (
          <div className="mt-4 text-sm text-green-700 bg-green-50 border border-green-200 rounded-lg p-3">
            {uploadMessage}
          </div>
        )}

        {uploadError && (
          <div className="mt-4 text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">
            {uploadError}
          </div>
        )}

        {validationReport && (
          <div className="mt-6 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
              <div
                className={
                  isDark
                    ? "border border-slate-800 rounded-xl p-4 bg-slate-900"
                    : "border border-gray-200 rounded-xl p-4 bg-gray-50"
                }
              >
                <p className={`text-xs ${textSub}`}>Rows Read</p>
                <p className={`text-xl font-bold ${textMain}`}>
                  {validationReport.total_rows_read ?? 0}
                </p>
              </div>

              <div className="border border-green-200 rounded-xl p-4 bg-green-50">
                <p className="text-xs text-green-700">Saved Rows</p>
                <p className="text-xl font-bold text-green-800">
                  {validationReport.saved_rows ?? 0}
                </p>
              </div>

              <div className="border border-red-200 rounded-xl p-4 bg-red-50">
                <p className="text-xs text-red-700">Dropped Rows</p>
                <p className="text-xl font-bold text-red-800">
                  {validationReport.dropped_rows ?? 0}
                </p>
              </div>

              <div className="border border-yellow-200 rounded-xl p-4 bg-yellow-50">
                <p className="text-xs text-yellow-700">Invalid Dates</p>
                <p className="text-xl font-bold text-yellow-800">
                  {(validationReport.invalid_date_rows ?? 0) +
                    (validationReport.missing_date_rows ?? 0)}
                </p>
              </div>

              <div className="border border-orange-200 rounded-xl p-4 bg-orange-50">
                <p className="text-xs text-orange-700">Revenue Issues</p>
                <p className="text-xl font-bold text-orange-800">
                  {(validationReport.invalid_revenue_rows ?? 0) +
                    (validationReport.missing_revenue_rows ?? 0)}
                </p>
              </div>

              <div className="border border-blue-200 rounded-xl p-4 bg-blue-50">
                <p className="text-xs text-blue-700">Duplicate Txn IDs</p>
                <p className="text-xl font-bold text-blue-800">
                  {validationReport.duplicate_transaction_id_rows ?? 0}
                </p>
              </div>
            </div>

            {!!validationReport.warnings?.length && (
              <div className="border border-yellow-200 bg-yellow-50 rounded-xl p-4">
                <h3 className="text-sm font-semibold text-yellow-900 mb-2">
                  Validation Warnings
                </h3>
                <ul className="space-y-1 text-sm text-yellow-800">
                  {validationReport.warnings.map((warning, index) => (
                    <li key={index}>• {warning}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {kpiData.map((kpi, idx) => (
          <KpiCard key={idx} {...kpi} />
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6">
        <RevenueChart data={safeData.monthly_revenue} />
        <ForecastChart />
      </div>

      <div className={`${panelClass} p-6`}>
        <div className="flex items-start justify-between gap-4 flex-wrap mb-6">
          <div>
            <h2 className={`text-xl font-bold ${textMain}`}>
              Proposal Evaluation Metrics
            </h2>
            <p className={`text-sm mt-1 ${textSub}`}>
              This section summarizes whether the implemented system is meeting
              the measurable benchmarks.
            </p>
          </div>

          {overallBadge}
        </div>

        {evaluationError ? (
          <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-4">
            {evaluationError}
          </div>
        ) : evaluationLoading ? (
          <p className={`text-sm ${textSub}`}>Loading evaluation metrics...</p>
        ) : (
          <>
            <div className={`${softPanelClass} p-4 mb-6`}>
              <div className="flex items-start justify-between gap-4 flex-wrap">
                <div>
                  <p className={`text-sm font-medium ${textMain}`}>
                    Measurable benchmarks reached: {measurableMet} /{" "}
                    {measurableTotal}
                  </p>
                  <p className={`text-xs mt-1 ${textSub}`}>
                    Forecast accuracy, churn discrimination, and response time
                    are auto-evaluated from the current dataset and backend
                    outputs.
                  </p>
                </div>

                <div className="flex items-center gap-2 text-xs">
                  <CalendarClock className="w-4 h-4 text-blue-600" />
                  <span className={mutedText}>
                    Last checked:{" "}
                    {evaluationLastChecked
                      ? evaluationLastChecked.toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })
                      : "N/A"}
                  </span>
                </div>
              </div>
            </div>

            <div className="mb-6 rounded-xl border border-blue-100 bg-blue-50 p-4">
              <div className="flex items-start gap-2">
                <Info className="w-4 h-4 text-blue-700 mt-0.5" />
                <div>
                  <p className="text-sm text-blue-900 font-medium">
                    Interpretation note
                  </p>
                  <p className="text-xs text-blue-700 mt-1 leading-5">
                    Forecast results may vary depending on dataset stability,
                    transaction volume, and recent seasonal changes. SUS remains
                    pending until real users complete a usability questionnaire.
                  </p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
              {renderEvalCard(
                "Forecast Accuracy (MAPE)",
                forecastMetric,
                "text-blue-700"
              )}
              {renderEvalCard(
                "Churn Classification (AUC)",
                churnMetric,
                "text-emerald-700"
              )}
              {renderEvalCard(
                "Average Response Time",
                responseMetric,
                "text-indigo-700"
              )}
              {renderEvalCard(
                "Usability Score (SUS)",
                susMetric,
                "text-amber-700"
              )}
            </div>

            {responseMetric?.checks?.length > 0 && (
              <div className="mt-6">
                <h3 className={`text-sm font-semibold mb-3 ${textMain}`}>
                  Response Time Breakdown
                </h3>

                <div
                  className={
                    isDark
                      ? "overflow-x-auto border border-slate-800 rounded-xl"
                      : "overflow-x-auto border border-gray-200 rounded-xl"
                  }
                >
                  <table className="min-w-full text-sm">
                    <thead
                      className={
                        isDark
                          ? "bg-slate-900 text-slate-300"
                          : "bg-gray-50 text-gray-700"
                      }
                    >
                      <tr>
                        <th className="text-left px-4 py-3 border-b">Check</th>
                        <th className="text-left px-4 py-3 border-b">
                          Time (s)
                        </th>
                        <th className="text-left px-4 py-3 border-b">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {responseMetric.checks.map((item, idx) => (
                        <tr
                          key={idx}
                          className={
                            isDark
                              ? "border-b border-slate-800 last:border-b-0"
                              : "border-b last:border-b-0"
                          }
                        >
                          <td className={`px-4 py-3 ${textMain}`}>
                            {item.label}
                          </td>
                          <td className={`px-4 py-3 ${textMain}`}>
                            {item.seconds?.toFixed(4)}
                          </td>
                          <td className="px-4 py-3">
                            {item.error ? (
                              <span className="text-red-600">Error</span>
                            ) : (
                              <span className="text-green-600">OK</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            <div className={`mt-6 text-xs ${mutedText}`}>
              These evaluation summaries are intended to support proposal
              benchmarking and demonstration. Final academic interpretation
              should also consider dataset limitations and user testing results.
            </div>
          </>
        )}
      </div>
    </div>
  );
}