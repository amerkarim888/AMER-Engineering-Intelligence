import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: "#08070b", 2: "#0f0c14", 3: "#17121d" },
        wine: { DEFAULT: "#6e2038", deep: "#4c1526", bright: "#a63a56" },
        obsidian: { DEFAULT: "#08070b", 800: "#0f0c14", 700: "#17121d" },
        emerald: { DEFAULT: "#10b981", bright: "#34d399", deep: "#047857" },
        pearl: { DEFAULT: "#f4f7f5", dim: "#b9c6bf" },
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "-apple-system", "Helvetica Neue", "Arial", "sans-serif"],
        mono: ["JetBrains Mono", "SFMono-Regular", "Consolas", "monospace"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(16,185,129,0.25), 0 24px 80px -32px rgba(16,185,129,0.45)",
      },
      backgroundImage: {
        metal: "linear-gradient(140deg,#f7faf8 0%,#cdd8d1 45%,#8e9c94 100%)",
      },
    },
  },
  plugins: [],
};

export default config;
