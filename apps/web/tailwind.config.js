const designTokens = require('./DESIGN_SYSTEM_TOKENS.json');

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: designTokens.colors,
      fontFamily: {
        sans: designTokens.typography.fontFamilies.sans,
        mono: designTokens.typography.fontFamilies.mono,
      },
      spacing: designTokens.spacing,
      borderRadius: designTokens.borderRadius,
      boxShadow: designTokens.shadows,
      screens: designTokens.breakpoints,
    },
  },
  plugins: [],
};