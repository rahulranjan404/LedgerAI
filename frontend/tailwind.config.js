/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#12141c",
        paper: "#f6f5f2",
        slate: {
          850: "#1a1d29",
          925: "#0d0f16",
        },
        signal: {
          amber: "#c98a2c",
          green: "#2f7d5c",
          red: "#b6462f",
        },
      },
      fontFamily: {
        display: ["'IBM Plex Serif'", "Georgia", "serif"],
        body: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "monospace"],
      },
    },
  },
  plugins: [],
};
