import { useState } from 'react';
import { cleanup, fireEvent, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NAV_GROUPS } from '@/components/nav-items';
import { renderWithProviders } from '@/test/render';
import { Sidebar } from './sidebar';

vi.mock('@/hooks/useAuth', () => ({
  useAuth: () => ({
    user: {
      id: 'diachinh@xa-a.local',
      email: 'diachinh@xa-a.local',
      fullName: 'Cán bộ Địa chính',
      roles: ['PAAMS Land Officer'],
      primaryRole: 'PAAMS Land Officer',
      locations: [],
      defaultLocation: 'ALL',
    },
    locationId: 'ALL',
    locationName: 'UBND Xã A',
    switchLocation: vi.fn(),
  }),
}));

const landOfficerGroups = NAV_GROUPS.filter(
  (g) => !g.allowedRoles || g.allowedRoles.includes('PAAMS Land Officer'),
).map((g) => ({
  ...g,
  items: g.items.filter((i) => !i.allowedRoles || i.allowedRoles.includes('PAAMS Land Officer')),
}));

describe('Sidebar', () => {
  afterEach(cleanup);

  it('shows the product, the location and every item a land officer may open', () => {
    renderWithProviders(<Sidebar groups={landOfficerGroups} />, { initialEntries: ['/land-parcels'] });
    expect(screen.getByText('PAAMS')).toBeTruthy();
    expect(screen.getByText('UBND Xã A')).toBeTruthy();
    const nav = screen.getByRole('navigation', { name: 'Điều hướng' });
    for (const label of ['Tổng quan', 'Hồ sơ thửa đất 5%', 'Hợp đồng cho thuê', 'Việc cần xử lý']) {
      expect(within(nav).getByRole('link', { name: label })).toBeTruthy();
    }
    expect(screen.queryByRole('link', { name: 'Kế hoạch bảo trì' })).toBeNull();
    expect(screen.queryByRole('link', { name: 'Tham số & Chính sách' })).toBeNull();
  });

  it('marks the open page and folds a group', () => {
    renderWithProviders(<Sidebar groups={landOfficerGroups} />, { initialEntries: ['/land-parcels/THUA-00001'] });
    expect(screen.getByRole('link', { name: 'Hồ sơ thửa đất 5%' }).getAttribute('aria-current')).toBe('page');
    const group = screen.getByRole('button', { name: 'Quỹ đất 5%' });
    const controlled = document.getElementById(group.getAttribute('aria-controls') ?? '');
    expect(controlled?.contains(screen.getByRole('link', { name: 'Hồ sơ thửa đất 5%' }))).toBe(true);
    fireEvent.click(group);
    expect(controlled?.hidden).toBe(true);
    expect(screen.queryByRole('link', { name: 'Hồ sơ thửa đất 5%' })).toBeNull();
  });

  it('folded: icons keep their names for screen readers', () => {
    renderWithProviders(<Sidebar groups={landOfficerGroups} isCollapsed />, { initialEntries: ['/home'] });
    expect(screen.getByRole('link', { name: 'Hồ sơ thửa đất 5%' })).toBeTruthy();
    expect(screen.queryByText('PAAMS')).toBeNull();
  });

  it('keeps keyboard focus on the fold toggle when its accessible name changes', () => {
    function StatefulSidebar() {
      const [collapsed, setCollapsed] = useState(false);
      return <Sidebar groups={landOfficerGroups} isCollapsed={collapsed} onToggleCollapsed={() => setCollapsed(!collapsed)} />;
    }
    renderWithProviders(<StatefulSidebar />);
    const fold = screen.getByRole('button', { name: 'Thu gọn thanh bên' });
    fold.focus();
    fireEvent.click(fold);
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Mở rộng thanh bên' }));
  });

  it('folds from the toggle at its foot, and the phone sheet has none', () => {
    const onToggle = vi.fn();
    renderWithProviders(<Sidebar groups={landOfficerGroups} onToggleCollapsed={onToggle} />, { initialEntries: ['/home'] });
    const toggle = screen.getByRole('button', { name: 'Thu gọn thanh bên' });
    expect(toggle.getAttribute('aria-expanded')).toBe('true');
    fireEvent.click(toggle);
    expect(onToggle).toHaveBeenCalledOnce();
    cleanup();
    renderWithProviders(<Sidebar groups={landOfficerGroups} onNavigate={vi.fn()} />, { initialEntries: ['/home'] });
    expect(screen.queryByRole('button', { name: /thanh bên/ })).toBeNull();
  });
});
