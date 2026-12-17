/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        asphalt: { 900: "#161A1D", 800: "#1E2327", 700: "#2B3237", 600: "#3B444A" },
        line: { DEFAULT: "#F5B700", dark: "#C99600" },
        concrete: { 50: "#F6F7F8", 100: "#ECEEF0", 200: "#D9DDE1", 500: "#6B767E" },
        sev: { low: "#2F7D5B", med: "#B7791F", high: "#C0392B" },
      },
      fontFamily: {
        sans: ['"Barlow"', "system-ui", "Segoe UI", "sans-serif"],
        display: ['"Barlow Condensed"', "Barlow", "Arial Narrow", "sans-serif"],
      },
    },
  },
  plugins: [],
};
