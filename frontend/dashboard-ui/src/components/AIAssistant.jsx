import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  MessageCircle,
  X,
  ArrowRight,
  Lightbulb,
  Sparkles,
  TrendingUp,
  Users,
  DollarSign,
  Package,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext.jsx";

export default function AIAssistant() {
  const { isDark } = useTheme();
  const [isOpen, setIsOpen] = useState(false);
  const [tipIndex, setTipIndex] = useState(0);

  const tips = useMemo(
    () => [
      {
        icon: TrendingUp,
        title: "Revenue Growth",
        text: "Focus on improving customer retention because retaining customers is usually much cheaper than constantly acquiring new ones.",
        cta: "/forecast",
        ctaLabel: "Open Forecast",
      },
      {
        icon: DollarSign,
        title: "Pricing Strategy",
        text: "Track your average selling price, recommended price, and expected change together so pricing decisions are easier to explain.",
        cta: "/price",
        ctaLabel: "Open Price",
      },
      {
        icon: Users,
        title: "Customer Retention",
        text: "Review churn risk regularly to identify high-risk customers early and plan targeted retention actions before they leave.",
        cta: "/churn",
        ctaLabel: "Open Churn",
      },
      {
        icon: Package,
        title: "Inventory Planning",
        text: "Use reorder point and safety stock together so you reduce stockouts without overbuying inventory.",
        cta: "/inventory",
        ctaLabel: "Open Inventory",
      },
      {
        icon: Lightbulb,
        title: "Decision Making",
        text: "Review KPIs and charts frequently so you catch trend changes early and adjust your business strategy faster.",
        cta: "/chatbot",
        ctaLabel: "Ask AI Chatbot",
      },
    ],
    []
  );

  const currentTip = tips[tipIndex];
  const TipIcon = currentTip.icon;

  return (
    <>
      <button
        onClick={() => setIsOpen((v) => !v)}
        className="fixed bottom-6 right-6 w-14 h-14 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 transition-colors flex items-center justify-center z-40"
        type="button"
      >
        {isOpen ? <X className="w-6 h-6" /> : <MessageCircle className="w-6 h-6" />}
      </button>

      {isOpen && (
        <div
          className={[
            "fixed bottom-24 right-6 w-[22rem] max-w-[calc(100vw-2rem)] border rounded-2xl shadow-2xl p-6 z-40",
            isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
          ].join(" ")}
        >
          <div className="mb-5 flex items-start justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-11 h-11 rounded-2xl bg-blue-600 flex items-center justify-center shrink-0">
                <Sparkles className="w-5 h-5 text-white" />
              </div>

              <div className="min-w-0">
                <h3
                  className={[
                    "text-lg font-bold truncate",
                    isDark ? "text-slate-100" : "text-gray-900",
                  ].join(" ")}
                >
                  AI Business Assistant
                </h3>
                <p
                  className={[
                    "text-xs",
                    isDark ? "text-slate-400" : "text-gray-600",
                  ].join(" ")}
                >
                  Smart tips based on your analytics tools
                </p>
              </div>
            </div>
          </div>

          <div
            className={[
              "rounded-2xl border p-4 mb-4",
              isDark ? "bg-slate-900 border-slate-800" : "bg-blue-50 border-blue-100",
            ].join(" ")}
          >
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-white/80 flex items-center justify-center shrink-0">
                <TipIcon className="w-5 h-5 text-blue-600" />
              </div>

              <div>
                <p
                  className={[
                    "text-sm font-semibold mb-1",
                    isDark ? "text-slate-100" : "text-gray-900",
                  ].join(" ")}
                >
                  {currentTip.title}
                </p>
                <p
                  className={[
                    "text-sm leading-6",
                    isDark ? "text-slate-300" : "text-gray-800",
                  ].join(" ")}
                >
                  {currentTip.text}
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between mb-4">
            <p className={["text-xs", isDark ? "text-slate-500" : "text-gray-500"].join(" ")}>
              Tip {tipIndex + 1} of {tips.length}
            </p>

            <div className="flex gap-1.5">
              {tips.map((_, index) => (
                <span
                  key={index}
                  className={[
                    "w-2 h-2 rounded-full",
                    index === tipIndex ? "bg-blue-600" : isDark ? "bg-slate-700" : "bg-gray-300",
                  ].join(" ")}
                />
              ))}
            </div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={() => setTipIndex((prev) => (prev + 1) % tips.length)}
              className={[
                "flex-1 text-sm font-medium py-2.5 px-3 rounded-xl transition-colors",
                isDark
                  ? "bg-slate-900 hover:bg-slate-800 text-slate-100 border border-slate-800"
                  : "bg-gray-100 hover:bg-gray-200 text-gray-900",
              ].join(" ")}
              type="button"
            >
              Next Tip
            </button>

            <Link
              to={currentTip.cta}
              onClick={() => setIsOpen(false)}
              className="flex-1 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium py-2.5 px-3 rounded-xl transition-colors flex items-center justify-center gap-2"
            >
              {currentTip.ctaLabel}
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      )}
    </>
  );
}