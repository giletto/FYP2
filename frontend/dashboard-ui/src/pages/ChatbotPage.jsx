import { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import axios from "axios";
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
import { useTheme } from "../context/ThemeContext.jsx";
import { ArrowLeft, Bot, SendHorizonal, Sparkles } from "lucide-react";

export default function ChatbotPage() {
  const { isDark } = useTheme();

  const [messages, setMessages] = useState([
    {
      id: "1",
      type: "ai",
      content:
        "Hello! I'm your AI Business Assistant. I can help with analytics, charts, forecasts, churn insights, pricing, inventory, profit trends, and product performance.",
      timestamp: new Date(),
      chart: null,
    },
  ]);

  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [lastChart, setLastChart] = useState(null);
  const messagesEndRef = useRef(null);

  const PIE_COLORS = [
    "#2563eb",
    "#16a34a",
    "#ea580c",
    "#9333ea",
    "#dc2626",
    "#0891b2",
    "#ca8a04",
    "#4f46e5",
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userText = input.trim();

    const userMessage = {
      id: Date.now().toString(),
      type: "user",
      content: userText,
      timestamp: new Date(),
      chart: null,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const res = await axios.post("http://127.0.0.1:8000/chatbot/query", {
        message: userText,
        session_id: "default",
        last_chart: lastChart,
      });

      const newChart = res.data?.chart || null;

      const aiMessage = {
        id: (Date.now() + 1).toString(),
        type: "ai",
        content: res.data?.reply || "I couldn't generate a response right now.",
        timestamp: new Date(),
        chart: newChart,
      };

      if (newChart) {
        setLastChart(newChart);
      }

      setMessages((prev) => [...prev, aiMessage]);
    } catch (err) {
      console.error("Chatbot API error:", err);

      const aiMessage = {
        id: (Date.now() + 1).toString(),
        type: "ai",
        content: "Sorry, I couldn't reach the assistant backend right now.",
        timestamp: new Date(),
        chart: null,
      };

      setMessages((prev) => [...prev, aiMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const formatNumber = (value) => {
    const num = Number(value || 0);
    return num.toLocaleString(undefined, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  };

  const renderChart = (chart) => {
    if (!chart || !Array.isArray(chart.data) || chart.data.length === 0) {
      return null;
    }

    const valueLabel = chart.label || chart.value_label || "Value";
    const hasManyPoints = chart.data.length > 10;
    const chartType = chart.type || "bar";

    const tooltipStyle = {
      backgroundColor: isDark ? "#020617" : "#fff",
      border: `1px solid ${isDark ? "#334155" : "#e5e7eb"}`,
      borderRadius: "8px",
      color: isDark ? "#e2e8f0" : "#111827",
    };

    return (
      <div
        className={[
          "mt-4 border rounded-2xl p-4 shadow-sm",
          isDark
            ? "bg-slate-950 border-slate-800"
            : "bg-white border-gray-200",
        ].join(" ")}
      >
        <h4
          className={[
            "text-sm font-semibold mb-3",
            isDark ? "text-slate-100" : "text-gray-900",
          ].join(" ")}
        >
          {chart.title || "Chart"}
        </h4>

        <div className="w-full h-80">
          <ResponsiveContainer width="100%" height="100%">
            {chartType === "line" ? (
              <LineChart
                data={chart.data}
                margin={{ top: 10, right: 20, left: 10, bottom: 40 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke={isDark ? "#1e293b" : "#f0f0f0"}
                />
                <XAxis
                  dataKey="label"
                  stroke={isDark ? "#94a3b8" : "#9ca3af"}
                  angle={hasManyPoints ? -25 : 0}
                  textAnchor={hasManyPoints ? "end" : "middle"}
                  interval={0}
                  height={hasManyPoints ? 70 : 40}
                />
                <YAxis stroke={isDark ? "#94a3b8" : "#9ca3af"} />
                <Tooltip
                  formatter={(value) => [formatNumber(value), valueLabel]}
                  contentStyle={tooltipStyle}
                />
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="#2563eb"
                  strokeWidth={3}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            ) : chartType === "pie" ? (
              <PieChart>
                <Tooltip
                  formatter={(value) => [formatNumber(value), valueLabel]}
                  contentStyle={tooltipStyle}
                />
                <Legend />
                <Pie
                  data={chart.data}
                  dataKey="value"
                  nameKey="label"
                  cx="50%"
                  cy="50%"
                  outerRadius={110}
                  label
                >
                  {chart.data.map((entry, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={PIE_COLORS[index % PIE_COLORS.length]}
                    />
                  ))}
                </Pie>
              </PieChart>
            ) : (
              <BarChart
                data={chart.data}
                margin={{ top: 10, right: 20, left: 10, bottom: 40 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke={isDark ? "#1e293b" : "#f0f0f0"}
                />
                <XAxis
                  dataKey="label"
                  stroke={isDark ? "#94a3b8" : "#9ca3af"}
                  angle={hasManyPoints ? -25 : 0}
                  textAnchor={hasManyPoints ? "end" : "middle"}
                  interval={0}
                  height={hasManyPoints ? 70 : 40}
                />
                <YAxis stroke={isDark ? "#94a3b8" : "#9ca3af"} />
                <Tooltip
                  formatter={(value) => [formatNumber(value), valueLabel]}
                  contentStyle={tooltipStyle}
                />
                <Bar dataKey="value" fill="#2563eb" radius={[8, 8, 0, 0]} />
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      </div>
    );
  };

  return (
    <div
      className={[
        "flex flex-col h-screen overflow-hidden",
        isDark ? "bg-slate-900" : "bg-slate-50",
      ].join(" ")}
    >
      <header
        className={[
          "shrink-0 border-b px-6 py-4",
          isDark
            ? "border-slate-800 bg-slate-950"
            : "border-gray-200 bg-white",
        ].join(" ")}
      >
        <div className="max-w-5xl mx-auto flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              to="/"
              className={[
                "inline-flex items-center justify-center w-10 h-10 rounded-xl transition",
                isDark
                  ? "bg-slate-900 text-slate-300 hover:bg-slate-800 hover:text-slate-100"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200 hover:text-gray-900",
              ].join(" ")}
            >
              <ArrowLeft className="w-5 h-5" />
            </Link>

            <div className="w-11 h-11 rounded-2xl bg-blue-600 flex items-center justify-center shrink-0">
              <Bot className="w-6 h-6 text-white" />
            </div>

            <div className="min-w-0">
              <h1
                className={[
                  "text-xl font-bold truncate",
                  isDark ? "text-slate-100" : "text-gray-900",
                ].join(" ")}
              >
                AI Business Assistant
              </h1>
              <p
                className={[
                  "text-sm truncate",
                  isDark ? "text-slate-400" : "text-gray-500",
                ].join(" ")}
              >
                Powered by your analytics and AI modules
              </p>
            </div>
          </div>

          <div
            className={[
              "hidden md:inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium",
              isDark
                ? "bg-slate-900 text-slate-300 border border-slate-800"
                : "bg-blue-50 text-blue-700 border border-blue-100",
            ].join(" ")}
          >
            <Sparkles className="w-4 h-4" />
            Analytics-aware assistant
          </div>
        </div>
      </header>

      <main className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="max-w-5xl mx-auto h-full px-6 py-8">
          <div className="space-y-6">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${
                  message.type === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div className="max-w-3xl w-full">
                  <div
                    className={`px-5 py-4 rounded-2xl shadow-sm ${
                      message.type === "user"
                        ? "bg-blue-600 text-white rounded-br-md ml-auto w-fit max-w-full"
                        : isDark
                        ? "bg-slate-800 text-slate-100 rounded-bl-md border border-slate-700"
                        : "bg-white text-gray-900 rounded-bl-md border border-gray-200"
                    }`}
                  >
                    <p className="text-sm leading-7 whitespace-pre-wrap">
                      {message.content}
                    </p>
                    <p
                      className={`text-xs mt-3 ${
                        message.type === "user"
                          ? "text-blue-100"
                          : isDark
                          ? "text-slate-400"
                          : "text-gray-500"
                      }`}
                    >
                      {message.timestamp.toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </p>
                  </div>

                  {message.type === "ai" &&
                    message.chart &&
                    renderChart(message.chart)}
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex justify-start">
                <div
                  className={[
                    "px-5 py-4 rounded-2xl rounded-bl-md shadow-sm",
                    isDark
                      ? "bg-slate-800 text-slate-100 border border-slate-700"
                      : "bg-white text-gray-900 border border-gray-200",
                  ].join(" ")}
                >
                  <div className="flex gap-2">
                    <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"></div>
                    <div
                      className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"
                      style={{ animationDelay: "0.2s" }}
                    ></div>
                    <div
                      className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"
                      style={{ animationDelay: "0.4s" }}
                    ></div>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>
      </main>

      <footer
        className={[
          "shrink-0 border-t px-6 py-4",
          isDark
            ? "border-slate-800 bg-slate-950"
            : "border-gray-200 bg-white",
        ].join(" ")}
      >
        <div className="max-w-5xl mx-auto">
          <form onSubmit={handleSendMessage} className="flex gap-3 items-end">
            <div className="flex-1">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about sales, profit, forecast, churn, pricing, inventory..."
                className={[
                  "w-full px-5 py-4 border rounded-2xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent",
                  isDark
                    ? "bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500"
                    : "bg-white border-gray-300 text-gray-900 placeholder:text-gray-400",
                ].join(" ")}
                disabled={isLoading}
              />
              <p
                className={[
                  "text-xs mt-2 px-1",
                  isDark ? "text-slate-400" : "text-gray-500",
                ].join(" ")}
              >
                Try asking: “show me profit by year”, “generate me a chart”, or “make it a line chart”
              </p>
            </div>

            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white rounded-2xl px-5 py-4 transition duration-200 disabled:cursor-not-allowed"
            >
              <SendHorizonal className="w-4 h-4" />
              Send
            </button>
          </form>
        </div>
      </footer>
    </div>
  );
}