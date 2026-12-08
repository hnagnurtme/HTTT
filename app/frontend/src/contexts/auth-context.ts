import { createContext } from 'react';
import type { AuthUser, PaamsRole } from '@/types/auth.types';

export interface AuthContextValue {
  user: AuthUser | null;
  isCheckingSession: boolean;
  locationId: string | null;
  locationName: string;
  allLocations: boolean;
  hasAnyRole: (allowed?: PaamsRole[]) => boolean;
  login: (usr: string, pwd: string) => Promise<void>;
  logout: () => Promise<void>;
  switchLocation: (locationId: string) => void;
  refreshSession: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
