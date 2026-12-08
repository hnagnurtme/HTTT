export type PaamsRole =
  | 'PAAMS Admin'
  | 'PAAMS Leader'
  | 'PAAMS Land Officer'
  | 'PAAMS Asset Officer'
  | 'PAAMS AI'
  | 'System Manager';

export interface LocationScope {
  id: string;
  name: string;
}

export interface AuthUser {
  id: string;
  email: string;
  fullName: string;
  roles: string[];
  primaryRole: string;
  locations: LocationScope[];
  defaultLocation: string;
}
