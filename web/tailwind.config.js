/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "hsl(var(--paper))",
        surface: "hsl(var(--surface))",
        ink: { DEFAULT: "hsl(var(--ink))", soft: "hsl(var(--ink-soft))" },
        line: "hsl(var(--line))",
        teal: { DEFAULT: "hsl(var(--teal))", deep: "hsl(var(--teal-deep))", wash: "hsl(var(--teal-wash))" },
        amber: { DEFAULT: "hsl(var(--amber))", wash: "hsl(var(--amber-wash))" },
        danger: "hsl(var(--danger))",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Fraunces", "Georgia", "serif"],
      },
      borderRadius: { xl: "1rem", "2xl": "1.25rem" },
      boxShadow: { card: "0 1px 2px rgba(28,25,23,.06), 0 4px 16px rgba(28,25,23,.05)" },
    },
  },
  plugins: [],
};
