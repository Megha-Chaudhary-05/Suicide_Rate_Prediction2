/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#fff7ed",
          100: "#ffedd5",
          200: "#fed7aa",
          300: "#fdba74",
          400: "#fb923c",
          500: "#f97316",
          600: "#ea580c",
          700: "#c2410c",
          800: "#9a3412",
          900: "#7c2d12",
        },
        ink: {
          950: "#0b0f1a",
          900: "#101623",
          800: "#171e2e",
          700: "#212a3d",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        display: ["'Sora'", "Inter", "system-ui", "sans-serif"],
      },
      backgroundImage: {
        "hero-gradient":
          "radial-gradient(1200px 500px at 15% -10%, rgba(249,115,22,0.18), transparent 55%), radial-gradient(900px 420px at 90% 0%, rgba(244,63,94,0.16), transparent 55%)",
        "card-shine":
          "linear-gradient(120deg, transparent 30%, rgba(255,255,255,0.06) 45%, rgba(255,255,255,0.12) 50%, rgba(255,255,255,0.06) 55%, transparent 70%)",
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(249,115,22,0.45)",
        "glow-rose": "0 0 40px -10px rgba(244,63,94,0.4)",
        card: "0 20px 45px -25px rgba(0,0,0,0.5)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "fade-in": {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        blob: {
          "0%,100%": { transform: "translate(0,0) scale(1)" },
          "33%": { transform: "translate(24px,-30px) scale(1.08)" },
          "66%": { transform: "translate(-18px,20px) scale(0.94)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-400px 0" },
          "100%": { backgroundPosition: "400px 0" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.6s cubic-bezier(0.22,1,0.36,1) both",
        "fade-in": "fade-in 0.5s ease both",
        blob: "blob 9s ease-in-out infinite",
        shimmer: "shimmer 1.6s linear infinite",
      },
      transitionDelay: {
        0: "0ms",
        75: "75ms",
        150: "150ms",
        225: "225ms",
        300: "300ms",
      },
    },
  },
  plugins: [],
};
