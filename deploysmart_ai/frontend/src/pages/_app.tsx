import type { AppProps } from 'next/app';
import { ChakraProvider, ColorModeScript, Box } from '@chakra-ui/react';
import { customTheme } from '../theme/customTheme';
import { UserProfileProvider } from '../components/context/UserProfileContext';
import { JourneyProvider } from '../components/context/JourneyContext';
import { I18nextProvider } from 'react-i18next';
import i18n from '../i18n';
import '../styles/globals.css';

function App({ Component, pageProps }: AppProps) {
  return (
    <ChakraProvider theme={customTheme}>
      <ColorModeScript initialColorMode={customTheme.config.initialColorMode} />
      <I18nextProvider i18n={i18n}>
        <UserProfileProvider>
          <JourneyProvider>
            <Box bg="black" minH="100vh">
              <Component {...pageProps} />
            </Box>
          </JourneyProvider>
        </UserProfileProvider>
      </I18nextProvider>
    </ChakraProvider>
  );
}

export default App;