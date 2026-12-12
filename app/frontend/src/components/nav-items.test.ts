import { describe, expect, it } from 'vitest';
import { NAV_GROUPS } from './nav-items';

/** Mô phỏng bộ lọc của AppLayout cho một role (Admin luôn thấy). */
function visibleKeys(role: string): string[] {
  const has = (allowed?: string[]) => !allowed || allowed.length === 0 || role === 'PAAMS Admin' || allowed.includes(role);
  return NAV_GROUPS.filter((g) => has(g.allowedRoles)).flatMap((g) => g.items.filter((i) => has(i.allowedRoles)).map((i) => i.key));
}

describe('sidebar for Leader (P2-6)', () => {
  const leader = visibleKeys('PAAMS Leader');
  it('shows Audit logs, Legal policies and Locations', () => {
    expect(leader).toEqual(expect.arrayContaining(['/audit-logs', '/legal-policies', '/locations']));
  });
  it('still hides admin-only entries', () => {
    expect(leader).not.toContain('/users');
    expect(leader).not.toContain('/settings');
  });
  it('Admin sees everything and Land Officer sees no admin group', () => {
    expect(visibleKeys('PAAMS Admin')).toEqual(expect.arrayContaining(['/users', '/settings', '/audit-logs']));
    expect(visibleKeys('PAAMS Land Officer')).not.toContain('/audit-logs');
  });
});
