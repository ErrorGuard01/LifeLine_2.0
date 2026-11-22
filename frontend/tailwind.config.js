/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        priority: {
          5: '#ef4444',
          4: '#f97316',
          3: '#eab308',
          2: '#3b82f6',
          1: '#10b981'
        }
      }
    },
  },
  plugins: [],
}
