import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

/**
 * IMPORTANT:
 * This does NOT load translations.
 * next-i18next already does that.
 *
 * This only initializes the React binding so useTranslation() works.
 */
if (!i18n.isInitialized) {
  i18n.use(initReactI18next).init({
    lng: 'en',
    fallbackLng: 'en',
    resources: {}, // <-- handled by next-i18next
    interpolation: { escapeValue: false },
  });
}

export default i18n;
