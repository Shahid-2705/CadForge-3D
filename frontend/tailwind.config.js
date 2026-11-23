/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        cad: {
          bg: "#F7F8FC",
          surface: "#FFFFFF",
          softBlue: "#EAF1FF",
          navy: "#163A75",
          primary: "#356AE6",
          accent: "#20A69A",
          border: "#DFE5EF",
          muted: "#718096",
          text: "#263750",
          warm: "#E9A65A",
          success: "#10B981",
          warning: "#F59E0B",
          danger: "#EF4444",
        }
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        display: ['"Space Grotesk"', '"Plus Jakarta Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'Fira Code', 'Menlo', 'monospace']
      },
      boxShadow: {
        subtle: '0 1px 3px 0 rgba(22, 58, 117, 0.05), 0 1px 2px 0 rgba(22, 58, 117, 0.03)',
        card: '0 4px 16px -2px rgba(22, 58, 117, 0.06), 0 2px 6px -1px rgba(22, 58, 117, 0.04)',
        elevated: '0 12px 28px -4px rgba(22, 58, 117, 0.10), 0 4px 12px -2px rgba(22, 58, 117, 0.06)',
        glow: '0 0 20px -3px rgba(53, 106, 230, 0.25)',
      }
    },
  },
  plugins: [],
}
