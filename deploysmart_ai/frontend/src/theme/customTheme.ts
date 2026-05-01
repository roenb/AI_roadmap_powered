import { extendTheme, type ThemeConfig } from '@chakra-ui/react';

const config: ThemeConfig = {
  initialColorMode: 'dark',
  useSystemColorMode: false,
};

export const customTheme = extendTheme({
  config,
  styles: {
    global: {
      body: {
        bg: '#020408',
        color: 'white',
        overflowX: 'hidden',
      },
      // CRITICAL DESIGN FIX: Force white typography !important for legibility on Clopaque surfaces
      'p, span, div, h1, h2, h3, h4, h5, h6, label, input, select, button, .chakra-text': {
        color: 'white !important',
      },
      // IMMERSIVE BACKGROUND KEYFRAMES
      '@keyframes colorWash': {
        '0%': { transform: 'translate(0, 0) rotate(0deg) scale(1)' },
        '50%': { transform: 'translate(15%, 5%) rotate(180deg) scale(1.1)' },
        '100%': { transform: 'translate(0, 0) rotate(360deg) scale(1)' },
      },
      '@keyframes colorWashReverse': {
        '0%': { transform: 'translate(0, 0) rotate(360deg) scale(1)' },
        '50%': { transform: 'translate(-15%, -5%) rotate(180deg) scale(1.1)' },
        '100%': { transform: 'translate(0, 0) rotate(0deg) scale(1)' },
      },
    },
  },
  colors: {
    brand: {
      neonPink: '#FF007A',
      electricCyan: '#00F2FF',
      deepNavy: '#0A0F1C',
      clopaque: 'rgba(10, 15, 28, 0.45)',
    },
  },
  components: {
    Tooltip: {
      baseStyle: {
        bg: 'brand.deepNavy',
        color: 'white',
        borderRadius: 'xl',
        border: '1px solid rgba(0, 242, 255, 0.2)',
        backdropFilter: 'blur(16px)',
      },
    },
    Button: {
      baseStyle: {
        borderRadius: 'full',
        fontWeight: '900',
        textTransform: 'uppercase',
        letterSpacing: '1px',
      },
    },
  },
});

export default customTheme;
