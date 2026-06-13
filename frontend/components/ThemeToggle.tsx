"use client";

import { useTheme } from "./ThemeProvider";

export default function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      onClick={toggle}
      aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
      title={isDark ? "Switch to pitch day mode" : "Switch to night mode"}
      style={{
        display: "flex",
        alignItems: "center",
        gap: "6px",
        padding: "6px 12px",
        borderRadius: "9999px",
        border: isDark ? "1px solid rgba(16,185,129,0.4)" : "1px solid rgba(5,150,105,0.4)",
        backgroundColor: isDark ? "rgba(16,185,129,0.08)" : "rgba(5,150,105,0.12)",
        cursor: "pointer",
        transition: "all 0.2s ease",
        fontSize: "13px",
        fontWeight: 600,
        color: isDark ? "#10b981" : "#065f46",
        whiteSpace: "nowrap",
      }}
    >
      {isDark ? (
        <>
          <span style={{ fontSize: "15px" }}>🌤️</span>
          <span>Day</span>
        </>
      ) : (
        <>
          <span style={{ fontSize: "15px" }}>🌙</span>
          <span>Night</span>
        </>
      )}
    </button>
  );
}
