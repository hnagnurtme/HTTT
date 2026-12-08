import dayjs from 'dayjs';
import 'dayjs/locale/vi';
import i18n, { type BackendModule } from 'i18next';
import { initReactI18next } from 'react-i18next';

export const LANGUAGES = [
  { code: 'vi', label: 'Tiếng Việt', short: 'VI' },
  { code: 'en', label: 'English', short: 'EN' },
] as const;
export type Language = (typeof LANGUAGES)[number]['code'];

export const LANGUAGE_STORAGE_KEY = 'app.lang';

const readLanguage = (): Language => {
  try {
    return localStorage.getItem(LANGUAGE_STORAGE_KEY) === 'en' ? 'en' : 'vi';
  } catch {
    return 'vi';
  }
};

const applyLanguage = (lng: string) => {
  document.documentElement.lang = lng;
  dayjs.locale(lng === 'en' ? 'en' : 'vi');
};

export const NAMESPACES = ['common', 'layout', 'auth', 'land', 'asset', 'review'] as const;
export type Namespace = (typeof NAMESPACES)[number];

const catalogue: BackendModule = {
  type: 'backend',
  init: () => { /* The catalogue needs no backend configuration. */ },
  read: (language, namespace, callback) => {
    if (language !== 'en') return callback(null, {});
    void import(`./locales/en/${namespace}.json`).then(
      (file: { default: Record<string, string> }) => callback(null, file.default),
      (error: Error) => callback(error, false),
    );
  },
};

const startingLanguage = readLanguage();
export const i18nReady = i18n.use(catalogue).use(initReactI18next).init({
  ns: [...NAMESPACES],
  defaultNS: 'common',
  fallbackNS: [...NAMESPACES],
  supportedLngs: ['vi', 'en'],
  lng: startingLanguage,
  fallbackLng: false,
  keySeparator: false,
  nsSeparator: false,
  interpolation: { escapeValue: false },
  returnEmptyString: false,
});
applyLanguage(startingLanguage);
i18n.on('languageChanged', applyLanguage);

export function setLanguage(lng: Language) {
  try { localStorage.setItem(LANGUAGE_STORAGE_KEY, lng); } catch { /* not remembered */ }
  void i18n.changeLanguage(lng);
}

export default i18n;
