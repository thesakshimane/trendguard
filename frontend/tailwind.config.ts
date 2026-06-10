import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./features/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}", "./types/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "rgb(var(--bg) / <alpha-value>)",
        panel: "rgb(var(--panel) / <alpha-value>)",
        panel2: "rgb(var(--panel-2) / <alpha-value>)",
        line: "rgb(var(--line) / <alpha-value>)",
        text: "rgb(var(--text) / <alpha-value>)",
        muted: "rgb(var(--muted) / <alpha-value>)",
        accent: {
          50: "#eef2ff",
          100: "#e0e7ff",
          200: "#c7d2fe",
          300: "#a5b4fc",
          400: "#818cf8",
          500: "#6366f1",
          600: "#4f46e5",
          700: "#4338ca"
        },
        amber: {
          400: "#fbbf24",
          500: "#f59e0b",
          600: "#d97706"
        },
        teal: {
          400: "#2dd4bf",
          500: "#14b8a6"
        },
        rose: {
          400: "#fb7185",
          500: "#f43f5e"
        }
      },
      boxShadow: {
        halo: "0 0 0 1px rgba(255,255,255,0.04), 0 24px 80px rgba(15,23,42,0.45)",
      },
      backgroundImage: {
        "dashboard-grid":
          "radial-gradient(circle at 1px 1px, rgba(148,163,184,.16) 1px, transparent 0)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" }
        }
      },
      animation: {
        "fade-up": "fade-up .45s ease-out both"
      }
    },
  },
  plugins: [],
};

export default config;

