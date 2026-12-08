import { clearCsrfToken, frappeClient } from './frappe-client';
import type { AuthUser, LocationScope, PaamsRole } from '@/types/auth.types';

const ROLE_PRIORITY: PaamsRole[] = [
  'PAAMS Admin',
  'System Manager',
  'PAAMS Leader',
  'PAAMS Land Officer',
  'PAAMS Asset Officer',
  'PAAMS AI',
];

function pickPrimaryRole(roles: string[]): string {
  for (const r of ROLE_PRIORITY) {
    if (roles.includes(r)) return r;
  }
  return roles[0] ?? 'User';
}

interface FrappeUserDoc {
  name: string;
  email?: string;
  full_name?: string;
  roles?: { role: string }[];
}

interface FrappeLocationDoc {
  name: string;
  location_name?: string;
}

export const authApi = {
  async login(usr: string, pwd: string): Promise<AuthUser> {
    clearCsrfToken();
    await frappeClient.post('/api/method/login', { usr, pwd });
    clearCsrfToken();
    return this.me();
  },

  async logout(): Promise<void> {
    try {
      await frappeClient.post('/api/method/logout');
    } finally {
      clearCsrfToken();
    }
  },

  async getLoggedUser(): Promise<string | null> {
    const res = await frappeClient.get<{ message: string }>('/api/method/frappe.auth.get_logged_user');
    const user = res.data?.message;
    if (!user || user === 'Guest') return null;
    return user;
  },

  async me(): Promise<AuthUser> {
    const loggedUser = await this.getLoggedUser();
    if (!loggedUser) {
      throw new Error('Not authenticated');
    }

    let fullName = loggedUser;
    let email = loggedUser;
    let roles: string[] = [];

    try {
      const userRes = await frappeClient.get<{ data: FrappeUserDoc }>(`/api/resource/User/${encodeURIComponent(loggedUser)}`);
      const doc = userRes.data?.data;
      if (doc) {
        fullName = doc.full_name || doc.name;
        email = doc.email || doc.name;
        roles = (doc.roles ?? []).map((r) => r.role);
      }
    } catch {
      // Non-admin users may not have full User doc read access
    }

    // Frappe strips the `roles` child table from /api/resource/User/<self> for non-System-Manager users.
    if (roles.length === 0) {
      try {
        const rolesRes = await frappeClient.get<{ message: string[] }>('/api/method/frappe.core.doctype.user.user.get_roles');
        roles = rolesRes.data?.message ?? [];
      } catch {
        roles = loggedUser === 'Administrator' ? ['System Manager', 'PAAMS Admin'] : [];
      }
    }

    if (loggedUser === 'Administrator' && !roles.includes('System Manager')) {
      roles = ['System Manager', ...roles];
    }

    let locations: LocationScope[] = [];
    try {
      const locRes = await frappeClient.get<{ data: FrappeLocationDoc[] }>('/api/resource/Location', {
        params: {
          filters: JSON.stringify([['is_group', '=', 0]]),
          fields: JSON.stringify(['name', 'location_name']),
          limit_page_length: 50,
          order_by: 'name asc',
        },
      });
      locations = (locRes.data?.data ?? []).map((loc) => ({
        id: loc.name,
        name: loc.location_name || loc.name,
      }));
    } catch {
      // Ignore if Location cannot be listed by current user
    }

    return {
      id: loggedUser,
      email,
      fullName,
      roles,
      primaryRole: pickPrimaryRole(roles),
      locations,
      defaultLocation: locations[0]?.id ?? 'ALL',
    };
  },
};
