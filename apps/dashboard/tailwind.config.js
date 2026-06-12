/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        noc: {
          bg: "#0c1017",
          panel: "#131a24",
          border: "#1e2a3a",
          critical: "#ef4444",
          major: "#f97316",
          minor: "#eab308",
          warning: "#3b82f6",
          info: "#6b7280",
        },
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
