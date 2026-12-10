import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    borderRadius: { none: "0px", DEFAULT: "4px", full: "9999px" },
    extend: {
      colors: {
        canvas: "#F6F5F0",
        paper: "#FFFFFF",
        line: "#D6D3CD",
        ink: "#1C1917",
        muted: "#57534E",
        field: { DEFAULT: "#155E3A", press: "#0F4A2D", soft: "#E6F1EA" },
        warn: { DEFAULT: "#B45309", soft: "#FEF3C7" },
        relay: "#16A34A",
        trip: { DEFAULT: "#DC2626", press: "#B91C1C" },
        disabled: "#E7E5E0",
      },
      fontFamily: {
        sans: ['system-ui', '-apple-system', '"Segoe UI"', 'Roboto', '"Noto Sans Devanagari"', '"Noto Sans"', 'Mangal', 'sans-serif'],
        mono: ['ui-monospace', '"SFMono-Regular"', 'Menlo', 'Consolas', '"Roboto Mono"', 'monospace'],
      },
      minHeight: { tap: "48px" },
      minWidth: { tap: "48px" },
    },
  },
  plugins: [],
};
export default config;
