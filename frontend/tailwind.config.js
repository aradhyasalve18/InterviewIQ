/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['"Plus Jakarta Sans"', 'system-ui', 'Segoe UI', 'sans-serif'] },
      colors: { ink: { 950: '#06060f', 900: '#0b0b1a', 800: '#12122a', 700: '#1b1b3a' }, brand: { violet: '#7c5cff', magenta: '#d946ef', cyan: '#22d3ee' } },
      boxShadow: { glow: '0 0 40px -8px rgba(124,92,255,.55)' },
    },
  },
  plugins: [],
}
