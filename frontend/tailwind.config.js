/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: { ivory: '#F7F4EF', charcoal: '#202020', taupe: '#A69B8D', beige: '#E9E2D8', clay: '#8C5A3C' },
      fontFamily: { serif: ['Fraunces', 'Georgia', 'serif'], sans: ['Inter', 'system-ui', 'sans-serif'] },
      boxShadow: { card: '0 1px 2px rgba(32,32,32,.06), 0 8px 24px -12px rgba(32,32,32,.18)' },
    },
  },
  plugins: [],
}
