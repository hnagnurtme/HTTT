import axios, { isAxiosError, type InternalAxiosRequestConfig } from 'axios';

export const ALL_LOCATIONS = '__ALL__';
export const STORAGE_LOCATION_KEY = 'paams.location';
export const STORAGE_USER_KEY = 'paams.user';
export const SESSION_ENDED_EVENT = 'paams:session-ended';

const MUTATING_METHODS = new Set(['post', 'put', 'patch', 'delete']);
let cachedCsrfToken: string | null = null;
let inflightCsrfPromise: Promise<string | null> | null = null;

function readCookie(name: string): string | null {
  const match = new RegExp(`(?:^|; )${name}=([^;]*)`).exec(document.cookie);
  return match ? decodeURIComponent(match[1]) : null;
}

export function clearCsrfToken(): void {
  cachedCsrfToken = null;
}

async function fetchCsrfToken(): Promise<string | null> {
  if (inflightCsrfPromise) return inflightCsrfPromise;
  inflightCsrfPromise = axios
    .get<{ message?: string }>('/api/method/paams.paams_core.api.get_csrf_token', {
      baseURL: import.meta.env.VITE_FRAPPE_BASE_URL ?? '',
      withCredentials: true,
      headers: { Accept: 'application/json' },
    })
    .then((res) => {
      const token = res.data?.message;
      if (token && token !== 'None') {
        cachedCsrfToken = token;
        return token;
      }
      return null;
    })
    .catch(() => null)
    .finally(() => {
      inflightCsrfPromise = null;
    });
  return inflightCsrfPromise;
}

async function resolveCsrfToken(): Promise<string | null> {
  if (cachedCsrfToken) return cachedCsrfToken;
  const fromCookie = readCookie('csrf_token');
  if (fromCookie && fromCookie !== 'None') {
    cachedCsrfToken = fromCookie;
    return fromCookie;
  }
  return fetchCsrfToken();
}

export const sessionStorageHelper = {
  getLocationId: (): string | null => {
    try {
      return localStorage.getItem(STORAGE_LOCATION_KEY);
    } catch {
      return null;
    }
  },
  setLocationId: (locationId: string | null) => {
    try {
      if (locationId) localStorage.setItem(STORAGE_LOCATION_KEY, locationId);
      else localStorage.removeItem(STORAGE_LOCATION_KEY);
    } catch {
      /* ignore private mode errors */
    }
  },
  clear: () => {
    cachedCsrfToken = null;
    try {
      localStorage.removeItem(STORAGE_USER_KEY);
      localStorage.removeItem(STORAGE_LOCATION_KEY);
    } catch {
      /* ignore */
    }
  },
};

export const frappeClient = axios.create({
  baseURL: import.meta.env.VITE_FRAPPE_BASE_URL ?? '',
  withCredentials: true,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
});

frappeClient.interceptors.request.use(async (config) => {
  const method = (config.method ?? 'get').toLowerCase();
  const url = config.url ?? '';
  const isLogin = url.includes('/api/method/login');
  if (MUTATING_METHODS.has(method) && !isLogin) {
    const csrfToken = await resolveCsrfToken();
    if (csrfToken) {
      config.headers['X-Frappe-CSRF-Token'] = csrfToken;
    }
  } else {
    const fromCookie = cachedCsrfToken ?? readCookie('csrf_token');
    if (fromCookie && fromCookie !== 'None') {
      config.headers['X-Frappe-CSRF-Token'] = fromCookie;
    }
  }
  return config;
});

type RetryableConfig = InternalAxiosRequestConfig & { _csrfRetried?: boolean };

frappeClient.interceptors.response.use(
  (response) => response,
  async (error: unknown) => {
    if (isAxiosError(error)) {
      const status = error.response?.status;
      const url = error.config?.url ?? '';
      const data = error.response?.data as { exc_type?: string; exception?: string } | undefined;
      const cfg = error.config as RetryableConfig | undefined;

      // Tự động lấy lại CSRF token mới và thử lại 1 lần khi Frappe trả về CSRFTokenError
      if (data?.exc_type === 'CSRFTokenError' && cfg && !cfg._csrfRetried) {
        cfg._csrfRetried = true;
        clearCsrfToken();
        const freshToken = await fetchCsrfToken();
        if (freshToken) {
          cfg.headers['X-Frappe-CSRF-Token'] = freshToken;
          return frappeClient.request(cfg);
        }
      }

      const isGuestBounce =
        status === 403 &&
        (data?.exc_type === 'AuthenticationError' ||
          (typeof data?.exception === 'string' && data.exception.includes('Login to access')));
      // Avoid firing session-ended while already trying to sign in or probing current user.
      const isAuthProbe = url.includes('/api/method/login') || url.includes('/api/method/frappe.auth.get_logged_user');
      if ((status === 401 || isGuestBounce) && !isAuthProbe) {
        sessionStorageHelper.clear();
        window.dispatchEvent(new Event(SESSION_ENDED_EVENT));
      }
    }
    return Promise.reject(error instanceof Error ? error : new Error(String(error)));
  },
);
