import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AxiosError, AxiosHeaders } from 'axios';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import i18n from '@/i18n';
import { TooltipProvider } from '@/components/ui/tooltip';
import LoginPage from './LoginPage';

const auth = vi.hoisted(() => ({
  user: null as { id: string } | null,
  isCheckingSession: false,
  login: vi.fn<(usr: string, pwd: string) => Promise<void>>(),
}));
vi.mock('@/hooks/useAuth', () => ({ useAuth: () => auth }));

function Landed() {
  const { pathname } = useLocation();
  return <div data-testid="landed">{pathname}</div>;
}

const mount = (state?: { from: string }) =>
  render(
    <TooltipProvider>
      <MemoryRouter initialEntries={[{ pathname: '/login', state }]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="*" element={<Landed />} />
        </Routes>
      </MemoryRouter>
    </TooltipProvider>,
  );

const fill = (username: string, password: string) => {
  fireEvent.change(screen.getByLabelText('Tên đăng nhập hoặc Email'), { target: { value: username } });
  fireEvent.change(screen.getByLabelText('Mật khẩu'), { target: { value: password } });
  fireEvent.click(screen.getByRole('button', { name: 'Đăng nhập' }));
};

const axios401 = () =>
  new AxiosError('Unauthorized', '401', undefined, undefined, {
    status: 401,
    statusText: '',
    headers: {},
    config: { headers: new AxiosHeaders() },
    data: {},
  });

describe('LoginPage', () => {
  beforeEach(() => {
    auth.user = null;
    auth.isCheckingSession = false;
    auth.login.mockReset();
  });
  afterEach(async () => {
    cleanup();
    await i18n.changeLanguage('vi');
  });

  it('validates both fields before calling login', async () => {
    mount();
    fireEvent.click(screen.getByRole('button', { name: 'Đăng nhập' }));
    expect(await screen.findByText('Nhập tên đăng nhập hoặc email')).toBeTruthy();
    expect(screen.getByText('Nhập mật khẩu')).toBeTruthy();
    expect(auth.login).not.toHaveBeenCalled();
  });

  it('allows username like Administrator as well as email', async () => {
    auth.login.mockResolvedValue(undefined);
    mount();
    fill('Administrator', 'admin');
    await waitFor(() => expect(screen.getByTestId('landed').textContent).toBe('/home'));
    expect(auth.login).toHaveBeenCalledWith('Administrator', 'admin');
  });

  it('shows the wrong-password callout on 401', async () => {
    auth.login.mockRejectedValue(axios401());
    mount();
    fill('diachinh@xa-a.local', 'wrong');
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.getByText('Tên đăng nhập hoặc mật khẩu không đúng.')).toBeTruthy();
  });

  it('translates a visible sign-in error when the language changes', async () => {
    auth.login.mockRejectedValue(axios401());
    mount();
    fill('diachinh@xa-a.local', 'wrong');
    expect(await screen.findByText('Tên đăng nhập hoặc mật khẩu không đúng.')).toBeTruthy();
    await act(() => i18n.changeLanguage('en'));
    expect(screen.getByText('Wrong username or password.')).toBeTruthy();
    expect(screen.queryByText('Tên đăng nhập hoặc mật khẩu không đúng.')).toBeNull();
  });

  it('shows the generic message on other failures', async () => {
    auth.login.mockRejectedValue(new Error('network'));
    mount();
    fill('diachinh@xa-a.local', 'pw');
    expect(await screen.findByText('Không thể đăng nhập. Thử lại sau.')).toBeTruthy();
  });

  it('lands on the page the user came from after a successful login', async () => {
    auth.login.mockResolvedValue(undefined);
    mount({ from: '/land-leases' });
    fill('diachinh@xa-a.local', 'pw');
    await waitFor(() => expect(screen.getByTestId('landed').textContent).toBe('/land-leases'));
  });

  it('redirects straight away when a session already exists', () => {
    auth.user = { id: 'Administrator' };
    mount({ from: '/infra' });
    expect(screen.getByTestId('landed').textContent).toBe('/infra');
  });

  it('toggles password visibility', () => {
    mount();
    const input = screen.getByLabelText<HTMLInputElement>('Mật khẩu');
    expect(input.type).toBe('password');
    fireEvent.click(screen.getByRole('button', { name: 'Hiện mật khẩu' }));
    expect(input.type).toBe('text');
  });
});
