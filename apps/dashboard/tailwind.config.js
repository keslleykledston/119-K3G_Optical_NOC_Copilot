/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        noc: {
          bg: "#0c0f14",
          panel: "#151a21",
          nested: "#1b212a",
          border: "rgba(255,255,255,0.09)",
          "border-emphasis": "rgba(255,255,255,0.16)",
          text: "#e6edf3",
          "text-secondary": "#8b949e",
          "text-tertiary": "#6e7681",
          critical: "#f85149",
          major: "#f0883e",
          minor: "#e3b341",
          warning: "#58a6ff",
          ok: "#3fb950",
        },
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
