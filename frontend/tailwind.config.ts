import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  safelist: [
    'bg-[#0a0a0a]', 'bg-[#111827]', 'text-[#10b981]', 
    'text-[#f59e0b]', 'text-[#f9fafb]', 'text-[#9ca3af]',
    'border-[#10b981]', 'bg-[#10b981]'
  ],
  theme: {
    extend: {
      colors: {
        background: '#0a0a0a',
        card: '#111827',
        primary: '#10b981',
        secondary: '#f59e0b',
        textPrimary: '#f9fafb',
        textSecondary: '#9ca3af',
        eliminated: '#ef4444'
      },
      backgroundImage: {
        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",
        "gradient-conic":
          "conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))",
      },
    },
  },
  plugins: [],
};
export default config;
