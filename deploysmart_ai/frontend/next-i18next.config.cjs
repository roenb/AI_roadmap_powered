const path = require('path');

module.exports = {
  i18n: {
    defaultLocale: 'en',
    locales: ['en', 'es', 'fr', 'de', 'vi'],
    localeDetection: false,
  },
  // Standardized path for public/locales migration
  localePath: path.resolve('./public/locales'),
  reloadOnPrerender: true,
  serializeConfig: false,
};