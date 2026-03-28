import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import Sidebar from "../components/Sidebar.jsx";
import TopNav from "../components/TopNav.jsx";
import AIAssistant from "../components/AIAssistant.jsx";
import {
  User,
  Bell,
  Moon,
  Sun,
  Monitor,
  Shield,
  Save,
  ClipboardList,
  CheckCircle2,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext.jsx";
import { useAuth } from "../context/AuthContext.jsx";

function ToggleRow({ title, description, checked, onChange, isDark }) {
  return (
    <div
      className={[
        "flex items-start justify-between gap-4 py-4 border-b last:border-b-0",
        isDark ? "border-slate-800" : "border-gray-100",
      ].join(" ")}
    >
      <div className="min-w-0">
        <h3
          className={[
            "text-sm font-medium",
            isDark ? "text-slate-100" : "text-gray-900",
          ].join(" ")}
        >
          {title}
        </h3>
        <p
          className={[
            "text-sm mt-1",
            isDark ? "text-slate-400" : "text-gray-500",
          ].join(" ")}
        >
          {description}
        </p>
      </div>

      <button
        type="button"
        onClick={onChange}
        className={[
          "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition",
          checked ? "bg-blue-600" : isDark ? "bg-slate-700" : "bg-gray-300",
        ].join(" ")}
      >
        <span
          className={[
            "inline-block h-5 w-5 transform rounded-full bg-white transition",
            checked ? "translate-x-5" : "translate-x-1",
          ].join(" ")}
        />
      </button>
    </div>
  );
}

function ThemeOption({ icon: Icon, label, active, onClick, isDark }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        "flex items-center gap-3 w-full rounded-xl border px-4 py-3 text-left transition",
        active
          ? "border-blue-200 bg-blue-50 text-blue-700"
          : isDark
          ? "border-slate-800 bg-slate-950 text-slate-300 hover:bg-slate-900"
          : "border-gray-200 bg-white text-gray-700 hover:bg-gray-50",
      ].join(" ")}
    >
      <Icon className="w-5 h-5" />
      <span className="text-sm font-medium">{label}</span>
    </button>
  );
}

const SUS_QUESTIONS = [
  "I would be happy to use this system frequently in my work.",
  "The system felt more complicated than necessary.",
  "I found the system easy to use.",
  "I think I would need support from someone technical to use this system effectively.",
  "The different features felt well integrated.",
  "There was too much inconsistency in how the system worked.",
  "I believe most people would learn to use this system quickly.",
  "The system felt awkward or cumbersome to use.",
  "I felt confident when using the system.",
  "I had to put in a lot of effort before I could use the system smoothly.",
];

const SCALE_LABELS = [
  "Strongly disagree",
  "Disagree",
  "Neutral",
  "Agree",
  "Strongly agree",
];

export default function SettingsPage() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const { themePreference, setThemePreference, isDark } = useTheme();
  const { token, user, updateUser } = useAuth();

  const [profile, setProfile] = useState({
    fullName: "Analytics User",
    email: "user@example.com",
    company: "My Business",
    role: "Business Owner",
  });

  const [notifications, setNotifications] = useState({
    revenueAlerts: true,
    churnAlerts: true,
    inventoryAlerts: true,
    forecastUpdates: true,
  });

  const [privacy, setPrivacy] = useState({
    rememberSessions: true,
    aiSuggestions: true,
  });

  const [saveMessage, setSaveMessage] = useState("");
  const [surveyMessage, setSurveyMessage] = useState("");
  const [surveyError, setSurveyError] = useState("");
  const [submittingSurvey, setSubmittingSurvey] = useState(false);

  const [susForm, setSusForm] = useState({
    name: "Analytics User",
    role: "Business Owner",
    comments: "",
    responses: Array(10).fill(3),
  });

  useEffect(() => {
    if (user) {
      const nextProfile = {
        fullName: user.fullName || "Analytics User",
        email: user.email || "user@example.com",
        company: user.company || "",
        role: user.role || "Business Owner",
      };

      setProfile(nextProfile);

      setSusForm((prev) => ({
        ...prev,
        name: nextProfile.fullName,
        role: nextProfile.role,
      }));
    }

    const savedNotifications = localStorage.getItem("settings_notifications");
    const savedPrivacy = localStorage.getItem("settings_privacy");

    if (savedNotifications) {
      try {
        setNotifications(JSON.parse(savedNotifications));
      } catch {}
    }

    if (savedPrivacy) {
      try {
        setPrivacy(JSON.parse(savedPrivacy));
      } catch {}
    }
  }, [user]);

  const handleProfileChange = (key, value) => {
    setProfile((prev) => ({
      ...prev,
      [key]: value,
    }));

    if (key === "fullName" || key === "role") {
      setSusForm((prev) => ({
        ...prev,
        [key === "fullName" ? "name" : "role"]: value,
      }));
    }
  };

  const handleNotificationToggle = (key) => {
    setNotifications((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const handlePrivacyToggle = (key) => {
    setPrivacy((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const handleSave = async () => {
    try {
      const res = await axios.post(
        "http://127.0.0.1:8000/auth/profile",
        {
          fullName: profile.fullName,
          company: profile.company,
          role: profile.role,
        },
        {
          headers: {
            "X-Auth-Token": token,
          },
        }
      );

      if (res.data?.status !== "ok") {
        setSaveMessage("");
        return;
      }

      if (res.data?.user) {
        updateUser(res.data.user);
      }

      localStorage.setItem("settings_notifications", JSON.stringify(notifications));
      localStorage.setItem("settings_privacy", JSON.stringify(privacy));

      setSaveMessage("Settings saved successfully.");

      setTimeout(() => {
        setSaveMessage("");
      }, 2500);
    } catch (err) {
      console.error("Save settings error:", err);
    }
  };

  const handleSurveyResponseChange = (index, value) => {
    setSusForm((prev) => {
      const updated = [...prev.responses];
      updated[index] = Number(value);
      return {
        ...prev,
        responses: updated,
      };
    });
  };

  const localPreviewScore = useMemo(() => {
    let total = 0;
    susForm.responses.forEach((value, index) => {
      if ((index + 1) % 2 === 1) {
        total += value - 1;
      } else {
        total += 5 - value;
      }
    });
    return (total * 2.5).toFixed(2);
  }, [susForm.responses]);

  const handleSurveySubmit = async (e) => {
    e.preventDefault();
    setSurveyMessage("");
    setSurveyError("");

    try {
      setSubmittingSurvey(true);

      const res = await axios.post(
        "http://127.0.0.1:8000/evaluation/sus",
        {
          name: susForm.name,
          role: susForm.role,
          comments: susForm.comments,
          responses: susForm.responses,
        },
        {
          headers: {
            "X-Auth-Token": token,
          },
        }
      );

      if (res.data?.status !== "ok") {
        setSurveyError(res.data?.message || "Failed to submit survey.");
        return;
      }

      setSurveyMessage(
        `Survey submitted successfully. SUS score recorded: ${res.data.result?.score?.toFixed?.(2) ?? res.data.result?.score}.`
      );
      setSusForm((prev) => ({
        ...prev,
        comments: "",
      }));
    } catch (err) {
      console.error("SUS submission error:", err);
      setSurveyError(
        err?.response?.data?.message || "Failed to submit survey. Please try again."
      );
    } finally {
      setSubmittingSurvey(false);
    }
  };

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
                <h1
                  className={[
                    "text-3xl font-bold",
                    isDark ? "text-slate-100" : "text-gray-900",
                  ].join(" ")}
                >
                  Settings
                </h1>
                <p
                  className={[
                    "mt-1",
                    isDark ? "text-slate-400" : "text-gray-600",
                  ].join(" ")}
                >
                  Manage your profile, notifications, appearance, preferences,
                  and evaluation survey.
                </p>
              </div>

              <button
                type="button"
                onClick={handleSave}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 transition"
              >
                <Save className="w-4 h-4" />
                Save Settings
              </button>
            </div>

            {saveMessage && (
              <div className="rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700">
                {saveMessage}
              </div>
            )}

            {surveyMessage && (
              <div className="rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" />
                {surveyMessage}
              </div>
            )}

            {surveyError && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {surveyError}
              </div>
            )}

            <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
              <div className="xl:col-span-2 space-y-6">
                <section
                  className={[
                    "border rounded-xl p-6",
                    isDark
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-gray-200",
                  ].join(" ")}
                >
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center">
                      <User className="w-5 h-5 text-blue-600" />
                    </div>
                    <div>
                      <h2
                        className={[
                          "text-lg font-semibold",
                          isDark ? "text-slate-100" : "text-gray-900",
                        ].join(" ")}
                      >
                        Profile
                      </h2>
                      <p
                        className={[
                          "text-sm",
                          isDark ? "text-slate-400" : "text-gray-500",
                        ].join(" ")}
                      >
                        Basic account and business details.
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label
                        className={[
                          "block text-sm font-medium mb-2",
                          isDark ? "text-slate-300" : "text-gray-700",
                        ].join(" ")}
                      >
                        Full Name
                      </label>
                      <input
                        type="text"
                        value={profile.fullName}
                        onChange={(e) =>
                          handleProfileChange("fullName", e.target.value)
                        }
                        className={[
                          "w-full border rounded-lg px-3 py-2 text-sm outline-none focus:border-blue-500",
                          isDark
                            ? "bg-slate-900 border-slate-700 text-slate-100"
                            : "bg-white border-gray-300 text-gray-900",
                        ].join(" ")}
                      />
                    </div>

                    <div>
                      <label
                        className={[
                          "block text-sm font-medium mb-2",
                          isDark ? "text-slate-300" : "text-gray-700",
                        ].join(" ")}
                      >
                        Email
                      </label>
                      <input
                        type="email"
                        value={profile.email}
                        readOnly
                        className={[
                          "w-full border rounded-lg px-3 py-2 text-sm outline-none opacity-80 cursor-not-allowed",
                          isDark
                            ? "bg-slate-900 border-slate-700 text-slate-100"
                            : "bg-white border-gray-300 text-gray-900",
                        ].join(" ")}
                      />
                    </div>

                    <div>
                      <label
                        className={[
                          "block text-sm font-medium mb-2",
                          isDark ? "text-slate-300" : "text-gray-700",
                        ].join(" ")}
                      >
                        Company
                      </label>
                      <input
                        type="text"
                        value={profile.company}
                        onChange={(e) =>
                          handleProfileChange("company", e.target.value)
                        }
                        className={[
                          "w-full border rounded-lg px-3 py-2 text-sm outline-none focus:border-blue-500",
                          isDark
                            ? "bg-slate-900 border-slate-700 text-slate-100"
                            : "bg-white border-gray-300 text-gray-900",
                        ].join(" ")}
                      />
                    </div>

                    <div>
                      <label
                        className={[
                          "block text-sm font-medium mb-2",
                          isDark ? "text-slate-300" : "text-gray-700",
                        ].join(" ")}
                      >
                        Role
                      </label>
                      <select
                        value={profile.role}
                        onChange={(e) =>
                          handleProfileChange("role", e.target.value)
                        }
                        className={[
                          "w-full border rounded-lg px-3 py-2 text-sm outline-none focus:border-blue-500",
                          isDark
                            ? "bg-slate-900 border-slate-700 text-slate-100"
                            : "bg-white border-gray-300 text-gray-900",
                        ].join(" ")}
                      >
                        <option>Business Owner</option>
                        <option>Manager</option>
                        <option>Sales Lead</option>
                        <option>Inventory Manager</option>
                        <option>Analyst</option>
                      </select>
                    </div>
                  </div>
                </section>

                <section
                  className={[
                    "border rounded-xl p-6",
                    isDark
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-gray-200",
                  ].join(" ")}
                >
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-10 h-10 rounded-xl bg-amber-50 flex items-center justify-center">
                      <Bell className="w-5 h-5 text-amber-600" />
                    </div>
                    <div>
                      <h2
                        className={[
                          "text-lg font-semibold",
                          isDark ? "text-slate-100" : "text-gray-900",
                        ].join(" ")}
                      >
                        Notifications
                      </h2>
                      <p
                        className={[
                          "text-sm",
                          isDark ? "text-slate-400" : "text-gray-500",
                        ].join(" ")}
                      >
                        Choose which alerts and updates you want to receive.
                      </p>
                    </div>
                  </div>

                  <div className="space-y-0">
                    <ToggleRow
                      title="Revenue Alerts"
                      description="Get notified when revenue trends change significantly."
                      checked={notifications.revenueAlerts}
                      onChange={() => handleNotificationToggle("revenueAlerts")}
                      isDark={isDark}
                    />

                    <ToggleRow
                      title="Churn Alerts"
                      description="Get notified when customer churn risk increases."
                      checked={notifications.churnAlerts}
                      onChange={() => handleNotificationToggle("churnAlerts")}
                      isDark={isDark}
                    />

                    <ToggleRow
                      title="Inventory Alerts"
                      description="Get notified when reorder urgency becomes high."
                      checked={notifications.inventoryAlerts}
                      onChange={() => handleNotificationToggle("inventoryAlerts")}
                      isDark={isDark}
                    />

                    <ToggleRow
                      title="Forecast Updates"
                      description="Get notified when new forecast summaries are available."
                      checked={notifications.forecastUpdates}
                      onChange={() => handleNotificationToggle("forecastUpdates")}
                      isDark={isDark}
                    />
                  </div>
                </section>

                <section
                  className={[
                    "border rounded-xl p-6",
                    isDark
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-gray-200",
                  ].join(" ")}
                >
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-10 h-10 rounded-xl bg-violet-50 flex items-center justify-center">
                      <ClipboardList className="w-5 h-5 text-violet-600" />
                    </div>
                    <div>
                      <h2
                        className={[
                          "text-lg font-semibold",
                          isDark ? "text-slate-100" : "text-gray-900",
                        ].join(" ")}
                      >
                        Usability Survey
                      </h2>
                      <p
                        className={[
                          "text-sm",
                          isDark ? "text-slate-400" : "text-gray-500",
                        ].join(" ")}
                      >
                        Please rate your experience honestly. Your responses help
                        evaluate how practical and usable the system feels in real use.
                      </p>
                    </div>
                  </div>

                  <form onSubmit={handleSurveySubmit} className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <label
                          className={[
                            "block text-sm font-medium mb-2",
                            isDark ? "text-slate-300" : "text-gray-700",
                          ].join(" ")}
                        >
                          Name
                        </label>
                        <input
                          type="text"
                          value={susForm.name}
                          onChange={(e) =>
                            setSusForm((prev) => ({ ...prev, name: e.target.value }))
                          }
                          className={[
                            "w-full border rounded-lg px-3 py-2 text-sm outline-none focus:border-blue-500",
                            isDark
                              ? "bg-slate-900 border-slate-700 text-slate-100"
                              : "bg-white border-gray-300 text-gray-900",
                          ].join(" ")}
                          required
                        />
                      </div>

                      <div>
                        <label
                          className={[
                            "block text-sm font-medium mb-2",
                            isDark ? "text-slate-300" : "text-gray-700",
                          ].join(" ")}
                        >
                          Role
                        </label>
                        <input
                          type="text"
                          value={susForm.role}
                          onChange={(e) =>
                            setSusForm((prev) => ({ ...prev, role: e.target.value }))
                          }
                          className={[
                            "w-full border rounded-lg px-3 py-2 text-sm outline-none focus:border-blue-500",
                            isDark
                              ? "bg-slate-900 border-slate-700 text-slate-100"
                              : "bg-white border-gray-300 text-gray-900",
                          ].join(" ")}
                          required
                        />
                      </div>
                    </div>

                    <div
                      className={[
                        "rounded-xl border p-4",
                        isDark
                          ? "border-slate-800 bg-slate-900"
                          : "border-gray-200 bg-gray-50",
                      ].join(" ")}
                    >
                      <p
                        className={[
                          "text-sm font-medium",
                          isDark ? "text-slate-200" : "text-gray-800",
                        ].join(" ")}
                      >
                        Response scale
                      </p>
                      <p
                        className={[
                          "text-xs mt-1",
                          isDark ? "text-slate-400" : "text-gray-500",
                        ].join(" ")}
                      >
                        1 = Strongly disagree, 2 = Disagree, 3 = Neutral, 4 = Agree, 5 = Strongly agree
                      </p>
                    </div>

                    <div className="space-y-5">
                      {SUS_QUESTIONS.map((question, index) => (
                        <div
                          key={index}
                          className={[
                            "rounded-xl border p-4",
                            isDark
                              ? "border-slate-800 bg-slate-900"
                              : "border-gray-200 bg-gray-50",
                          ].join(" ")}
                        >
                          <p
                            className={[
                              "text-sm font-medium mb-3",
                              isDark ? "text-slate-100" : "text-gray-900",
                            ].join(" ")}
                          >
                            {index + 1}. {question}
                          </p>

                          <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
                            {SCALE_LABELS.map((label, scoreIndex) => {
                              const scoreValue = scoreIndex + 1;
                              const active = susForm.responses[index] === scoreValue;

                              return (
                                <button
                                  key={label}
                                  type="button"
                                  onClick={() =>
                                    handleSurveyResponseChange(index, scoreValue)
                                  }
                                  className={[
                                    "rounded-lg border px-3 py-2 text-sm transition",
                                    active
                                      ? "border-blue-200 bg-blue-50 text-blue-700"
                                      : isDark
                                      ? "border-slate-700 bg-slate-950 text-slate-300 hover:bg-slate-800"
                                      : "border-gray-300 bg-white text-gray-700 hover:bg-gray-50",
                                  ].join(" ")}
                                >
                                  <div className="font-semibold">{scoreValue}</div>
                                  <div className="text-xs mt-1">{label}</div>
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      ))}
                    </div>

                    <div>
                      <label
                        className={[
                          "block text-sm font-medium mb-2",
                          isDark ? "text-slate-300" : "text-gray-700",
                        ].join(" ")}
                      >
                        Additional comments
                      </label>
                      <textarea
                        rows={4}
                        value={susForm.comments}
                        onChange={(e) =>
                          setSusForm((prev) => ({
                            ...prev,
                            comments: e.target.value,
                          }))
                        }
                        placeholder="Share anything that felt especially helpful, confusing, or frustrating."
                        className={[
                          "w-full border rounded-lg px-3 py-2 text-sm outline-none focus:border-blue-500 resize-none",
                          isDark
                            ? "bg-slate-900 border-slate-700 text-slate-100 placeholder:text-slate-500"
                            : "bg-white border-gray-300 text-gray-900 placeholder:text-gray-400",
                        ].join(" ")}
                      />
                    </div>

                    <div
                      className={[
                        "flex items-center justify-between gap-4 flex-wrap rounded-xl border p-4",
                        isDark
                          ? "border-slate-800 bg-slate-900"
                          : "border-gray-200 bg-gray-50",
                      ].join(" ")}
                    >
                      <div>
                        <p
                          className={[
                            "text-sm font-medium",
                            isDark ? "text-slate-100" : "text-gray-900",
                          ].join(" ")}
                        >
                          Current SUS preview
                        </p>
                        <p
                          className={[
                            "text-xs mt-1",
                            isDark ? "text-slate-400" : "text-gray-500",
                          ].join(" ")}
                        >
                          Based on your current responses, the calculated score would be:
                        </p>
                      </div>
                      <div className="text-2xl font-bold text-blue-600">
                        {localPreviewScore}
                      </div>
                    </div>

                    <button
                      type="submit"
                      disabled={submittingSurvey}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-violet-600 text-white hover:bg-violet-700 transition disabled:opacity-50"
                    >
                      <ClipboardList className="w-4 h-4" />
                      {submittingSurvey ? "Submitting..." : "Submit Survey"}
                    </button>
                  </form>
                </section>
              </div>

              <div className="space-y-6">
                <section
                  className={[
                    "border rounded-xl p-6",
                    isDark
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-gray-200",
                  ].join(" ")}
                >
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-10 h-10 rounded-xl bg-indigo-50 flex items-center justify-center">
                      <Moon className="w-5 h-5 text-indigo-600" />
                    </div>
                    <div>
                      <h2
                        className={[
                          "text-lg font-semibold",
                          isDark ? "text-slate-100" : "text-gray-900",
                        ].join(" ")}
                      >
                        Appearance
                      </h2>
                      <p
                        className={[
                          "text-sm",
                          isDark ? "text-slate-400" : "text-gray-500",
                        ].join(" ")}
                      >
                        Choose your preferred theme.
                      </p>
                    </div>
                  </div>

                  <div className="space-y-3">
                    <ThemeOption
                      icon={Sun}
                      label="Light Mode"
                      active={themePreference === "light"}
                      onClick={() => setThemePreference("light")}
                      isDark={isDark}
                    />

                    <ThemeOption
                      icon={Moon}
                      label="Dark Mode"
                      active={themePreference === "dark"}
                      onClick={() => setThemePreference("dark")}
                      isDark={isDark}
                    />

                    <ThemeOption
                      icon={Monitor}
                      label="System Default"
                      active={themePreference === "system"}
                      onClick={() => setThemePreference("system")}
                      isDark={isDark}
                    />
                  </div>
                </section>

                <section
                  className={[
                    "border rounded-xl p-6",
                    isDark
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-gray-200",
                  ].join(" ")}
                >
                  <div className="flex items-center gap-3 mb-6">
                    <div className="w-10 h-10 rounded-xl bg-emerald-50 flex items-center justify-center">
                      <Shield className="w-5 h-5 text-emerald-600" />
                    </div>
                    <div>
                      <h2
                        className={[
                          "text-lg font-semibold",
                          isDark ? "text-slate-100" : "text-gray-900",
                        ].join(" ")}
                      >
                        Privacy
                      </h2>
                      <p
                        className={[
                          "text-sm",
                          isDark ? "text-slate-400" : "text-gray-500",
                        ].join(" ")}
                      >
                        Control session and assistant behavior.
                      </p>
                    </div>
                  </div>

                  <div className="space-y-0">
                    <ToggleRow
                      title="Remember Sessions"
                      description="Keep your local session and preferences saved."
                      checked={privacy.rememberSessions}
                      onChange={() => handlePrivacyToggle("rememberSessions")}
                      isDark={isDark}
                    />

                    <ToggleRow
                      title="AI Suggestions"
                      description="Allow the assistant to suggest insights and actions."
                      checked={privacy.aiSuggestions}
                      onChange={() => handlePrivacyToggle("aiSuggestions")}
                      isDark={isDark}
                    />
                  </div>
                </section>

                <section
                  className={[
                    "border rounded-xl p-6",
                    isDark
                      ? "bg-slate-950 border-slate-800"
                      : "bg-white border-gray-200",
                  ].join(" ")}
                >
                  <h2
                    className={[
                      "text-lg font-semibold mb-3",
                      isDark ? "text-slate-100" : "text-gray-900",
                    ].join(" ")}
                  >
                    Current Summary
                  </h2>
                  <div
                    className={[
                      "space-y-2 text-sm",
                      isDark ? "text-slate-400" : "text-gray-600",
                    ].join(" ")}
                  >
                    <p>
                      <span
                        className={[
                          "font-medium",
                          isDark ? "text-slate-200" : "text-gray-800",
                        ].join(" ")}
                      >
                        User:
                      </span>{" "}
                      {profile.fullName}
                    </p>
                    <p>
                      <span
                        className={[
                          "font-medium",
                          isDark ? "text-slate-200" : "text-gray-800",
                        ].join(" ")}
                      >
                        Company:
                      </span>{" "}
                      {profile.company}
                    </p>
                    <p>
                      <span
                        className={[
                          "font-medium",
                          isDark ? "text-slate-200" : "text-gray-800",
                        ].join(" ")}
                      >
                        Role:
                      </span>{" "}
                      {profile.role}
                    </p>
                    <p>
                      <span
                        className={[
                          "font-medium",
                          isDark ? "text-slate-200" : "text-gray-800",
                        ].join(" ")}
                      >
                        Theme:
                      </span>{" "}
                      {themePreference}
                    </p>
                    <p>
                      <span
                        className={[
                          "font-medium",
                          isDark ? "text-slate-200" : "text-gray-800",
                        ].join(" ")}
                      >
                        SUS Preview:
                      </span>{" "}
                      {localPreviewScore}
                    </p>
                  </div>
                </section>
              </div>
            </div>
          </div>
        </main>
      </div>

      <AIAssistant />
    </div>
  );
}