import { extendTheme } from '@chakra-ui/react';

const theme = extendTheme({
  config: {
    initialColorMode: 'dark',
    useSystemColorMode: false,
  },
  colors: {
    brand: {
      500: '#00F2FF', // VOS Cyan
      600: '#FF007A', // VOS Pink
    },
  },
  styles: {
    global: {
      body: {
        bg: 'black', // Particles sit behind this
        color: 'white',
      },
      // FORCE ALL LINKS TO WHITE
      a: {
        color: 'white !important',
        _hover: {
          textDecoration: 'none',
          color: '#00F2FF !important',
          textShadow: '0 0 10px #00F2FF',
        },
      },
    },
  },
  components: {
    Button: {
      baseStyle: {
        borderRadius: '4px',
        textTransform: 'uppercase',
        fontWeight: '900',
      },
    },
  },
});

export default theme;