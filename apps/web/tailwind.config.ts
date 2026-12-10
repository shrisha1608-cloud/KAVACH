import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class", '[data-theme="dark"]'],
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "var(--bg)",
        surface: {
          DEFAULT: "var(--surface)",
          subtle: "var(--surface-subtle)",
        },
        ink: {
          DEFAULT: "var(--ink)",
          muted: "var(--ink-muted)",
        },
        edge: "var(--border)",
        brand: {
          DEFAULT: "var(--brand)",
          hover: "var(--brand-hover)",
          tint: "var(--brand-tint)",
          ink: "var(--brand-ink)",
        },
        accent: {
          DEFAULT: "var(--accent)",
          tint: "var(--accent-tint)",
        },
        verdict: {
          stop: "var(--verdict-stop)",
          "stop-bg": "var(--verdict-stop-bg)",
          "stop-ink": "var(--verdict-stop-ink)",
          pause: "var(--verdict-pause)",
          "pause-border": "var(--verdict-pause-border)",
          "pause-bg": "var(--verdict-pause-bg)",
          check: "var(--verdict-check)",
          "check-bg": "var(--verdict-check-bg)",
          none: "var(--verdict-none)",
          "none-bg": "var(--verdict-none-bg)",
        },
        chat: {
          bg: "var(--chat-bg)",
          incoming: "var(--chat-incoming)",
          outgoing: "var(--chat-outgoing)",
        },
      },
      borderRadius: {
        card: "1rem",
        control: "0.75rem",
      },
      boxShadow: {
        card: "var(--shadow-card)",
      },
      fontFamily: {
        display: [
          "var(--font-display)",
          "var(--font-tamil)",
          "var(--font-devanagari)",
          "var(--font-telugu)",
          "var(--font-malayalam)",
          "system-ui",
          "sans-serif",
        ],
        sans: [
          "var(--font-latin)",
          "var(--font-tamil)",
          "var(--font-devanagari)",
          "var(--font-telugu)",
          "var(--font-malayalam)",
          "system-ui",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
