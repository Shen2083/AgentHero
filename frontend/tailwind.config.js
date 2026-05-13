/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['Fraunces', 'Georgia', 'serif'],
        body: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'monospace'],
      },
      colors: {
        ink: '#1A1A1A',
        parchment: '#F5F1EB',
        paper: '#FBF8F2',
        // Verdict colours
        trust: '#2D5F3F',
        caution: '#B8732B',
        avoid: '#8A2E2E',
        rule: '#D8D2C5',
      },
    },
  },
  plugins: [],
};
