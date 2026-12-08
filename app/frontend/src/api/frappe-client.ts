import axios, { isAxiosError } from 'axios';

export const ALL_LOCATIONS = '__ALL__';
export const STORAGE_LOCATION_KEY = 'paams.location';
export const STORAGE_USER_KEY = 'paams.user';
export const SESSION_ENDED_EVENT = 'paams:session-ended';

function readCookie(name: string): string | null {
  const match = new RegExp(`(?:^|; )${name}=([^;]*)`).exec(document.cookie);
  return match ? decodeURIComponent(match[1]) : null;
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

frappeClient.interceptors.request.use((config) => {
  const csrfToken = readCookie('csrf_token');
  if (csrfToken && csrfToken !== 'None') {
    config.headers['X-Frappe-CSRF-Token'] = csrfToken;
  }
  return config;
});

frappeClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (isAxiosError(error)) {
      const status = error.response?.status;
      const url = error.config?.url ?? '';
      const data = error.response?.data as { exc_type?: string; exception?: string } | undefined;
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
