/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: ['class', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        // Legacy utility names are bridged to Noevanta semantic tokens so the
        // existing components migrate without a rewrite. Values are RGB
        // channels, which keeps Tailwind opacity modifiers working.
        charcoal: {
          950: 'rgb(var(--legacy-canvas) / <alpha-value>)',
          900: 'rgb(var(--legacy-surface) / <alpha-value>)',
          850: 'rgb(var(--legacy-surface-2) / <alpha-value>)',
          800: 'rgb(var(--legacy-surface-3) / <alpha-value>)',
          700: 'rgb(var(--legacy-border) / <alpha-value>)',
          600: 'rgb(var(--legacy-border-strong) / <alpha-value>)',
        },
        slate: {
          100: 'rgb(var(--legacy-ink) / <alpha-value>)',
          200: 'rgb(var(--legacy-ink) / <alpha-value>)',
          300: 'rgb(var(--legacy-ink-2) / <alpha-value>)',
          400: 'rgb(var(--legacy-muted) / <alpha-value>)',
          500: 'rgb(var(--legacy-disabled) / <alpha-value>)',
          950: 'rgb(var(--legacy-ink) / <alpha-value>)',
        },
        teal: {
          100: 'rgb(var(--legacy-accent) / <alpha-value>)',
          200: 'rgb(var(--legacy-accent) / <alpha-value>)',
          300: 'rgb(var(--legacy-accent) / <alpha-value>)',
          // Electric Cobalt is reserved for focus/indicators; 400 is used for
          // small labels, so it maps to the text-safe Accessible Blue instead.
          400: 'rgb(var(--legacy-accent) / <alpha-value>)',
          500: 'rgb(var(--legacy-action) / <alpha-value>)',
          600: 'rgb(var(--legacy-action) / <alpha-value>)',
        },
        sky: {
          200: 'rgb(var(--legacy-info) / <alpha-value>)',
          300: 'rgb(var(--legacy-info) / <alpha-value>)',
          400: 'rgb(var(--legacy-info) / <alpha-value>)',
          500: 'rgb(var(--legacy-info-strong) / <alpha-value>)',
        },
        rose: {
          200: 'rgb(var(--legacy-danger) / <alpha-value>)',
          300: 'rgb(var(--legacy-danger) / <alpha-value>)',
          400: 'rgb(var(--legacy-danger) / <alpha-value>)',
          500: 'rgb(var(--legacy-danger) / <alpha-value>)',
        },
        amber: {
          100: 'rgb(var(--legacy-warning) / <alpha-value>)',
          200: 'rgb(var(--legacy-warning) / <alpha-value>)',
          300: 'rgb(var(--legacy-warning) / <alpha-value>)',
          400: 'rgb(var(--legacy-warning) / <alpha-value>)',
          500: 'rgb(var(--legacy-warning) / <alpha-value>)',
        },
        emerald: {
          200: 'rgb(var(--legacy-success) / <alpha-value>)',
          300: 'rgb(var(--legacy-success) / <alpha-value>)',
          400: 'rgb(var(--legacy-success) / <alpha-value>)',
          500: 'rgb(var(--legacy-success) / <alpha-value>)',
        },
        indigo: {
          300: 'rgb(var(--legacy-info) / <alpha-value>)',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Tamil', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        editorial: ['Newsreader', 'Georgia', 'Times New Roman', 'serif'],
        mono: ['IBM Plex Mono', 'JetBrains Mono', 'Fira Code', 'ui-monospace', 'monospace'],
      },
      borderRadius: {
        sm: '6px',
        DEFAULT: '10px',
        md: '10px',
        lg: '14px',
        xl: '20px',
      },
      boxShadow: {
        1: 'var(--nv-shadow-1)',
        2: 'var(--nv-shadow-2)',
        3: 'var(--nv-shadow-3)',
      },
    },
  },
  plugins: [],
}
