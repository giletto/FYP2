import { useState } from "react";
import axios from "axios";
import Sidebar from "../components/Sidebar.jsx";
import TopNav from "../components/TopNav.jsx";
import AIAssistant from "../components/AIAssistant.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import {
  DollarSign,
  TrendingUp,
  BadgeDollarSign,
  BarChart3,
  Search,
  Sparkles,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
} from "lucide-react";

export default function PricePage() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const { isDark } = useTheme();
  const { token } = useAuth();
  const [productId, setProductId] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleOptimize = async (e) => {
    e.preventDefault();

    if (!productId.trim()) {
      setError("Please enter a product ID.");
      setData(null);
      return;
    }

    try {
      setLoading(true);
      setError("");
      setData(null);

      const res = await axios.get(
        `http://127.0.0.1:8000/price/optimize/${encodeURIComponent(
          productId.trim()
        )}`,
        {
          headers: {
            "X-Auth-Token": token,
          },
        }
      );

      const payload = res.data?.result;

      if (!payload || payload.status !== "ok") {
        setError(
          payload?.message || "Failed to load price optimization result."
        );
        return;
      }

      setData(payload);
    } catch (err) {
      console.error("Price API error:", err);
      setError(
        err?.response?.data?.result?.message ||
          "Failed to load price optimization result."
      );
    } finally {
      setLoading(false);
    }
  };

  const getActionLabel = () => {
    if (!data) return "";
    if (data.recommended_price > data.avg_unit_price) return "Increase Price";
    if (data.recommended_price < data.avg_unit_price) return "Reduce Price";
    return "Maintain Price";
  };

  const getActionStyle = () => {
    if (!data) return "";
    if (data.recommended_price > data.avg_unit_price)
      return "bg-green-50 text-green-700 border-green-200";
    if (data.recommended_price < data.avg_unit_price)
      return "bg-orange-50 text-orange-700 border-orange-200";
    return "bg-blue-50 text-blue-700 border-blue-200";
  };

  const getActionIcon = () => {
    if (!data) return null;
    if (data.recommended_price > data.avg_unit_price) {
      return <ArrowUpRight className="w-4 h-4" />;
    }
    if (data.recommended_price < data.avg_unit_price) {
      return <ArrowDownRight className="w-4 h-4" />;
    }
    return <Minus className="w-4 h-4" />;
  };

  const panelClass = [
    "border rounded-2xl shadow-sm",
    isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
  ].join(" ");

  const softPanelClass = [
    "border rounded-2xl",
    isDark ? "bg-slate-900 border-slate-800" : "bg-gray-50 border-gray-200",
  ].join(" ");

  const inputClass = [
    "w-full border rounded-xl px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition",
    isDark
      ? "bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500"
      : "bg-white border-gray-300 text-gray-900 placeholder:text-gray-400",
  ].join(" ");

  const textMain = isDark ? "text-slate-100" : "text-gray-900";
  const textSub = isDark ? "text-slate-400" : "text-gray-600";
  const textMuted = isDark ? "text-slate-500" : "text-gray-500";

  const expectedChange = Number(data?.expected_change_percent || 0);
  const recommendedPrice = Number(data?.recommended_price || 0);
  const avgPrice = Number(data?.avg_unit_price || 0);
  const priceGap = recommendedPrice - avgPrice;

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
                  Price Optimization
                </h1>
                <p className={`mt-1 ${textSub}`}>
                  AI-assisted pricing recommendations based on historical sales
                  performance.
                </p>
              </div>

              {data && (
                <div
                  className={[
                    "inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-medium",
                    getActionStyle(),
                  ].join(" ")}
                >
                  {getActionIcon()}
                  {getActionLabel()}
                </div>
              )}
            </div>

            <div className={`${panelClass} p-6`}>
              <div className="flex items-center gap-3 mb-5">
                <div className="w-11 h-11 rounded-2xl bg-blue-50 flex items-center justify-center">
                  <Search className="w-5 h-5 text-blue-600" />
                </div>
                <div>
                  <h2 className={`text-lg font-semibold ${textMain}`}>
                    Analyze Product Pricing
                  </h2>
                  <p className={`text-sm ${textSub}`}>
                    Enter a product ID to generate an optimized pricing recommendation.
                  </p>
                </div>
              </div>

              <form
                onSubmit={handleOptimize}
                className="flex flex-col lg:flex-row gap-4 items-start lg:items-end"
              >
                <div className="w-full lg:max-w-xl">
                  <label
                    className={[
                      "block text-sm font-medium mb-2",
                      isDark ? "text-slate-300" : "text-gray-700",
                    ].join(" ")}
                  >
                    Product ID
                  </label>
                  <input
                    type="text"
                    value={productId}
                    onChange={(e) => setProductId(e.target.value)}
                    placeholder="Enter product ID, e.g. FUR-BO-10001798"
                    className={inputClass}
                  />
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Sparkles className="w-4 h-4" />
                  {loading ? "Optimizing..." : "Optimize Price"}
                </button>
              </form>

              {error && (
                <div className="mt-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded-xl p-4">
                  {error}
                </div>
              )}
            </div>

            {loading && (
              <div className={`${panelClass} p-6`}>
                <p className={textSub}>Loading price recommendation...</p>
              </div>
            )}

            {data && (
              <>
                <div className={`${softPanelClass} p-5`}>
                  <div className="flex items-start justify-between gap-4 flex-wrap">
                    <div>
                      <p className={`text-sm ${textMuted}`}>Analyzed Product</p>
                      <h3 className={`text-xl font-bold mt-1 ${textMain}`}>
                        {data.product_id}
                      </h3>
                    </div>

                    <div className="text-right">
                      <p className={`text-sm ${textMuted}`}>Price Difference</p>
                      <h3
                        className={`text-xl font-bold mt-1 ${
                          priceGap > 0
                            ? "text-green-600"
                            : priceGap < 0
                            ? "text-orange-500"
                            : isDark
                            ? "text-slate-100"
                            : "text-gray-900"
                        }`}
                      >
                        {priceGap >= 0 ? "+" : ""}
                        ${priceGap.toFixed(2)}
                      </h3>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Current Avg Price</p>
                      <DollarSign className="w-5 h-5 text-blue-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      ${avgPrice.toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Average historical selling price
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Recommended Price</p>
                      <BadgeDollarSign className="w-5 h-5 text-green-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      ${recommendedPrice.toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Suggested optimized selling price
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Expected Change</p>
                      <TrendingUp className="w-5 h-5 text-orange-500" />
                    </div>
                    <h3
                      className={`text-2xl font-bold ${
                        expectedChange > 0
                          ? "text-green-600"
                          : expectedChange < 0
                          ? "text-orange-500"
                          : textMain
                      }`}
                    >
                      {expectedChange.toFixed(2)}%
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Estimated pricing adjustment impact
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Total Revenue</p>
                      <BarChart3 className="w-5 h-5 text-purple-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      ${Number(data.total_revenue).toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Historical revenue for this product
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className={`${panelClass} p-5`}>
                    <p className={`text-sm ${textMuted}`}>Transactions</p>
                    <h3 className={`text-2xl font-bold mt-2 ${textMain}`}>
                      {Number(data.transaction_count).toLocaleString()}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Historical transactions used for recommendation
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <p className={`text-sm ${textMuted}`}>Avg Quantity Sold</p>
                    <h3 className={`text-2xl font-bold mt-2 ${textMain}`}>
                      {Number(data.avg_quantity_sold).toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Average units sold per transaction
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <p className={`text-sm ${textMuted}`}>Total Quantity Sold</p>
                    <h3 className={`text-2xl font-bold mt-2 ${textMain}`}>
                      {Number(data.total_quantity_sold).toLocaleString()}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Total historical quantity sold
                    </p>
                  </div>
                </div>

                <div className="bg-green-50 border border-green-200 rounded-2xl p-6">
                  <h3 className="text-lg font-semibold text-green-900 mb-3">
                    Price Explanation
                  </h3>
                  <p className="text-green-800 leading-7">
                    The recommendation is based on historical demand and sales
                    behavior for this product. The current average selling price
                    is{" "}
                    <span className="font-semibold">
                      ${Number(data.avg_unit_price).toFixed(2)}
                    </span>
                    , while the optimized recommendation is{" "}
                    <span className="font-semibold">
                      ${Number(data.recommended_price).toFixed(2)}
                    </span>
                    . The system estimated an expected pricing adjustment of{" "}
                    <span className="font-semibold">
                      {Number(data.expected_change_percent).toFixed(2)}%
                    </span>
                    , with the main reason being{" "}
                    <span className="font-semibold">{data.reason}</span>.
                  </p>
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