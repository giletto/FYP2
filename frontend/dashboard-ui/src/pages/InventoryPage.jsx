import { useState } from "react";
import axios from "axios";
import Sidebar from "../components/Sidebar.jsx";
import TopNav from "../components/TopNav.jsx";
import AIAssistant from "../components/AIAssistant.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import {
  Package,
  Boxes,
  ShieldCheck,
  ShoppingCart,
  Search,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
} from "lucide-react";

export default function InventoryPage() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const { isDark } = useTheme();
  const { token } = useAuth();
  const [productId, setProductId] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRecommend = async (e) => {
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
        `http://127.0.0.1:8000/inventory/recommend/${encodeURIComponent(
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
        setError(payload?.message || "Failed to load inventory recommendation.");
        return;
      }

      setData(payload);
    } catch (err) {
      console.error("Inventory API error:", err);
      setError(
        err?.response?.data?.result?.message ||
          "Failed to load inventory recommendation."
      );
    } finally {
      setLoading(false);
    }
  };

  const getActionLabel = () => {
    if (!data) return "";
    if (data.reorder_point >= 40) return "Restock Soon";
    if (data.reorder_point >= 20) return "Monitor Stock";
    return "Low Urgency";
  };

  const getActionStyle = () => {
    if (!data) return "";
    if (data.reorder_point >= 40) return "bg-red-50 text-red-700 border-red-200";
    if (data.reorder_point >= 20) return "bg-yellow-50 text-yellow-700 border-yellow-200";
    return "bg-green-50 text-green-700 border-green-200";
  };

  const getActionIcon = () => {
    if (!data) return null;
    if (data.reorder_point >= 40) return <AlertTriangle className="w-4 h-4" />;
    return <CheckCircle2 className="w-4 h-4" />;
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
                  Inventory Optimization
                </h1>
                <p className={`mt-1 ${textSub}`}>
                  AI-assisted inventory planning using demand, EOQ, safety stock,
                  and reorder point.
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
                    Analyze Inventory Recommendation
                  </h2>
                  <p className={`text-sm ${textSub}`}>
                    Enter a product ID to calculate EOQ, safety stock, and reorder point.
                  </p>
                </div>
              </div>

              <form
                onSubmit={handleRecommend}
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
                    placeholder="Enter product ID, e.g. FUR-CH-10000454"
                    className={inputClass}
                  />
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Sparkles className="w-4 h-4" />
                  {loading ? "Analyzing..." : "Get Recommendation"}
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
                <p className={textSub}>Loading inventory recommendation...</p>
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
                      <p className={`text-sm ${textMuted}`}>Urgency Level</p>
                      <h3
                        className={`text-xl font-bold mt-1 ${
                          data.reorder_point >= 40
                            ? "text-red-600"
                            : data.reorder_point >= 20
                            ? "text-yellow-500"
                            : "text-green-600"
                        }`}
                      >
                        {getActionLabel()}
                      </h3>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Avg Daily Demand</p>
                      <Package className="w-5 h-5 text-blue-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      {Number(data.avg_daily_demand).toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Estimated average units needed per day
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>EOQ</p>
                      <Boxes className="w-5 h-5 text-green-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      {Number(data.EOQ).toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Suggested economic order quantity
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Safety Stock</p>
                      <ShieldCheck className="w-5 h-5 text-orange-500" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      {Number(data.safety_stock).toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Buffer stock to reduce stockout risk
                    </p>
                  </div>

                  <div className={`${panelClass} p-5`}>
                    <div className="flex items-center justify-between mb-3">
                      <p className={`text-sm ${textMuted}`}>Reorder Point</p>
                      <ShoppingCart className="w-5 h-5 text-purple-600" />
                    </div>
                    <h3 className={`text-2xl font-bold ${textMain}`}>
                      {Number(data.reorder_point).toFixed(2)}
                    </h3>
                    <p className={`text-sm mt-2 ${textSub}`}>
                      Restock trigger level for this product
                    </p>
                  </div>
                </div>

                <div className="bg-orange-50 border border-orange-200 rounded-2xl p-6">
                  <h3 className="text-lg font-semibold text-orange-900 mb-3">
                    Inventory Explanation
                  </h3>
                  <p className="text-orange-800 leading-7">
                    The recommendation is based on product demand behavior. This
                    product has an average daily demand of{" "}
                    <span className="font-semibold">
                      {Number(data.avg_daily_demand).toFixed(2)}
                    </span>
                    , with a safety stock level of{" "}
                    <span className="font-semibold">
                      {Number(data.safety_stock).toFixed(2)}
                    </span>
                    . Based on EOQ analysis, the suggested order quantity is{" "}
                    <span className="font-semibold">
                      {Number(data.EOQ).toFixed(2)}
                    </span>
                    , and restocking should be considered when stock falls near
                    the reorder point of{" "}
                    <span className="font-semibold">
                      {Number(data.reorder_point).toFixed(2)}
                    </span>
                    .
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