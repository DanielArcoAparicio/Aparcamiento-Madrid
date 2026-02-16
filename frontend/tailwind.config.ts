import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Roboto", "Helvetica Neue", "Arial", "sans-serif"],
      },
      colors: {
        "ser-verde": "#22c55e",
        "ser-azul": "#3b82f6",
        zbedep: "#ef4444",
        "zone-free": "#eab308",
        "zone-gray": "#6b7280",
      },
    },
  },
  plugins: [],
} satisfies Config;
