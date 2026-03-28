import { useTheme } from "../context/ThemeContext.jsx";

export default function KpiCard({ title, value, change, isPositive, icon: Icon }) {
  const { isDark } = useTheme();

  return (
    <div
      className={[
        "border rounded-xl p-6 hover:shadow-lg transition-shadow duration-300",
        isDark ? "bg-slate-950 border-slate-800" : "bg-white border-gray-200",
      ].join(" ")}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className={["text-sm font-medium", isDark ? "text-slate-400" : "text-gray-600"].join(" ")}>
            {title}
          </p>
          <h3 className={["text-2xl font-bold mt-2", isDark ? "text-slate-100" : "text-gray-900"].join(" ")}>
            {value}
          </h3>
          <p
            className={`text-sm font-medium mt-3 ${
              isPositive ? "text-green-600" : "text-red-600"
            }`}
          >
            {change}
          </p>
        </div>
        <div className={["p-3 rounded-lg", isDark ? "bg-slate-900" : "bg-blue-50"].join(" ")}>
          {Icon && <Icon className="w-6 h-6 text-blue-600" />}
        </div>
      </div>
    </div>
  );
}