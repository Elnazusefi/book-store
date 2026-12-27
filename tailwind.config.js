/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./templates/**/*.html", "./**/templates/**/*.html", "./static/js/**/*.js"],
  safelist: ["address-default-input"],
  darkMode: "class",
  theme: { extend: {
    transitionDuration: { DEFAULT: "220ms" },
    transitionTimingFunction: { DEFAULT: "cubic-bezier(.22, 1, .36, 1)" },
    fontFamily: { sans: ["Vazirmatn", "Tahoma", "sans-serif"] },
    colors: {
      brand: "rgb(var(--color-brand) / <alpha-value>)",
      primary: "rgb(var(--color-primary) / <alpha-value>)",
      secondary: "rgb(var(--color-secondary) / <alpha-value>)",
      paper: "rgb(var(--color-paper) / <alpha-value>)",
      surface: "rgb(var(--color-surface) / <alpha-value>)",
      accent: "rgb(var(--color-accent) / <alpha-value>)",
      "accent-fill": "rgb(var(--color-accent-fill) / <alpha-value>)",
      ink: "rgb(var(--color-ink) / <alpha-value>)",
      muted: "rgb(var(--color-muted) / <alpha-value>)",
      border: "rgb(var(--color-border) / <alpha-value>)",
      success: "rgb(var(--color-success) / <alpha-value>)",
      error: "rgb(var(--color-error) / <alpha-value>)"
    },
    boxShadow: { soft: "0 16px 45px rgba(38,63,58,.10)", card: "0 8px 28px rgba(53,52,49,.07)" }, borderRadius: { "4xl": "2rem" }
  }}, plugins: [require("@tailwindcss/forms"), require("@tailwindcss/typography")]
};
