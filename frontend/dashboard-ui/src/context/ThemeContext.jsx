import { createContext, useContext, useEffect, useMemo, useState } from "react";

const ThemeContext = createContext(null);

function getSystemTheme() {
  if (typeof window === "undefined") return "light";
  return window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

export function ThemeProvider({ children }) {
  const [themePreference, setThemePreference] = useState(() => {
    return localStorage.getItem("theme_preference") || "light";
  });

  const resolvedTheme =
    themePreference === "system" ? getSystemTheme() : themePreference;

  useEffect(() => {
    localStorage.setItem("theme_preference", themePreference);
  }, [themePreference]);

  useEffect(() => {
    const root = document.documentElement;

    root.classList.remove("light", "dark");
    root.classList.add(resolvedTheme);

    if (resolvedTheme === "dark") {
      root.style.colorScheme = "dark";
      document.body.style.backgroundColor = "#020617";
    } else {
      root.style.colorScheme = "light";
      document.body.style.backgroundColor = "#f8fafc";
    }
  }, [resolvedTheme]);

  useEffect(() => {
    if (themePreference !== "system") return;

    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const handler = () => {
      const root = document.documentElement;
      const nextTheme = media.matches ? "dark" : "light";
      root.classList.remove("light", "dark");
      root.classList.add(nextTheme);
      root.style.colorScheme = nextTheme;
      document.body.style.backgroundColor =
        nextTheme === "dark" ? "#020617" : "#f8fafc";
    };

    media.addEventListener("change", handler);
    return () => media.removeEventListener("change", handler);
  }, [themePreference]);

  const value = useMemo(
    () => ({
      themePreference,
      resolvedTheme,
      setThemePreference,
      isDark: resolvedTheme === "dark",
    }),
    [themePreference, resolvedTheme]
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const context = useContext(ThemeContext);

  if (!context) {
    throw new Error("useTheme must be used inside ThemeProvider");
  }

  return context;
}