import { useEffect, useEffectEvent, useState, type ReactNode } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { authApi } from '@/api/auth.api';
import {
  ALL_LOCATIONS,
  SESSION_ENDED_EVENT,
  STORAGE_LOCATION_KEY,
  STORAGE_USER_KEY,
  sessionStorageHelper,
} from '@/api/frappe-client';
import { AuthContext } from '@/contexts/auth-context';
import type { AuthUser, PaamsRole } from '@/types/auth.types';

function readStoredUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(STORAGE_USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(readStoredUser);
  const [isCheckingSession, setIsCheckingSession] = useState<boolean>(true);
  const [locationId, setLocationId] = useState<string | null>(() => sessionStorageHelper.getLocationId());
  const queryClient = useQueryClient();

  const adopt = (next: AuthUser) => {
    const isAdmin = next.roles.includes('System Manager') || next.roles.includes('PAAMS Admin') || next.roles.includes('PAAMS Leader');
    const current = sessionStorageHelper.getLocationId();
    const accessible = [...next.locations.map((l) => l.id), ...(isAdmin || next.locations.length === 0 ? [ALL_LOCATIONS] : [])];
    const fallback = isAdmin ? ALL_LOCATIONS : (next.locations[0]?.id ?? ALL_LOCATIONS);
    const chosen = current && accessible.includes(current) ? current : fallback;

    if (current && chosen !== current) void queryClient.resetQueries();
    sessionStorageHelper.setLocationId(chosen);
    setLocationId(chosen);
    try {
      localStorage.setItem(STORAGE_USER_KEY, JSON.stringify(next));
    } catch {
      /* ignore */
    }
    setUser(next);
  };

  const onSessionRestored = useEffectEvent((fresh: AuthUser) => {
    adopt(fresh);
  });

  useEffect(() => {
    let live = true;
    authApi
      .me()
      .then((fresh) => {
        if (live) onSessionRestored(fresh);
      })
      .catch(() => {
        if (live) {
          sessionStorageHelper.clear();
          setUser(null);
          setLocationId(null);
        }
      })
      .finally(() => {
        if (live) setIsCheckingSession(false);
      });
    return () => {
      live = false;
    };
  }, []);

  useEffect(() => {
    const ended = () => {
      queryClient.clear();
      setUser(null);
      setLocationId(null);
    };
    const onStorage = (e: StorageEvent) => {
      if (e.key === null || (e.key === STORAGE_USER_KEY && e.newValue === null)) ended();
      else if (e.key === STORAGE_LOCATION_KEY && e.newValue) {
        setLocationId(e.newValue);
        void queryClient.resetQueries();
      }
    };
    window.addEventListener(SESSION_ENDED_EVENT, ended);
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener(SESSION_ENDED_EVENT, ended);
      window.removeEventListener('storage', onStorage);
    };
  }, [queryClient]);

  const login = async (usr: string, pwd: string) => {
    const me = await authApi.login(usr, pwd);
    queryClient.clear();
    adopt(me);
  };

  const switchLocation = (next: string) => {
    if (next === locationId) return;
    sessionStorageHelper.setLocationId(next);
    setLocationId(next);
    void queryClient.resetQueries();
  };

  const refreshSession = async () => {
    adopt(await authApi.me());
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      /* best effort */
    }
    sessionStorageHelper.clear();
    queryClient.clear();
    setUser(null);
    setLocationId(null);
  };

  const hasAnyRole = (allowed?: PaamsRole[]) => {
    if (!allowed || allowed.length === 0) return true;
    if (!user) return false;
    if (user.roles.includes('System Manager') || user.roles.includes('PAAMS Admin')) return true;
    return allowed.some((r) => user.roles.includes(r));
  };

  const allLocations = locationId === ALL_LOCATIONS || !locationId;
  const locationName = allLocations ? 'UBND Xã A (Toàn địa bàn)' : user?.locations.find((l) => l.id === locationId)?.name ?? locationId;

  return (
    <AuthContext.Provider
      value={{
        user,
        isCheckingSession,
        locationId,
        locationName,
        allLocations,
        hasAnyRole,
        login,
        logout,
        switchLocation,
        refreshSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
