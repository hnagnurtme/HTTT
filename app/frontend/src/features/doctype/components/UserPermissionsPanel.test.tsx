import { cleanup, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/test/render';
import { UserPermissionsPanel } from './UserPermissionsPanel';

const list = vi.fn();
vi.mock('@/api/doctype.api', async (orig) => {
  const actual = await orig<typeof import('@/api/doctype.api')>();
  return { ...actual, doctypeApi: { ...actual.doctypeApi, list: (...a: unknown[]) => list(...a) } };
});

describe('UserPermissionsPanel', () => {
  beforeEach(() => vi.clearAllMocks());
  afterEach(cleanup);

  it('lists the user permissions read-only', async () => {
    list.mockResolvedValue([{ name: 'UP-1', allow: 'Location', for_value: 'Thôn Hà Nam' }]);
    renderWithProviders(<UserPermissionsPanel userId="a@x" />);
    expect(await screen.findByText('Thôn Hà Nam')).toBeTruthy();
    expect(list.mock.calls[0][1].filters).toEqual([['user', '=', 'a@x']]);
  });

  it('falls back to a Desk link when the list cannot be loaded', async () => {
    list.mockRejectedValue(new Error('403'));
    renderWithProviders(<UserPermissionsPanel userId="a@x" />);
    await waitFor(() => expect(screen.getByRole('link', { name: 'Frappe Desk' })).toBeTruthy());
    expect(screen.getByRole('link', { name: 'Frappe Desk' }).getAttribute('href')).toContain('/app/user-permission?user=a%40x');
  });
});
