import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

if (!i18n.isInitialized) {
  i18n.use(initReactI18next).init({
    lng: 'en',
    fallbackLng: 'en',
    supportedLngs: ['en', 'de', 'es', 'fr', 'vi'],
    defaultNS: 'simulator',
    interpolation: { escapeValue: false },
    react: { useSuspense: false }
  });
}

export default i18n;