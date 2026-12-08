import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { notify } from '@/lib/notify';
import { Toaster } from './toast';

describe('Toaster', () => {
  afterEach(() => { cleanup(); vi.useRealTimers(); });

  it('shows a toast raised from outside React, with its title, and closes it on the button', () => {
    render(<Toaster />);
    act(() => { notify.error('Không lưu được', 'fport must be 1..223'); });
    expect(screen.getByRole('alert').textContent).toContain('Không lưu được');
    expect(screen.getByText('fport must be 1..223')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Đóng thông báo' }));
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('stacks toasts and drops each after 5 s', () => {
    vi.useFakeTimers();
    render(<Toaster />);
    act(() => { notify.success('Đã lưu đăng ký'); notify.success('Đã gán network server'); });
    expect(screen.getAllByRole('status')).toHaveLength(2);
    act(() => { vi.advanceTimersByTime(5000); });
    expect(screen.queryAllByRole('status')).toHaveLength(0);
  });

  it('keeps an error until it is closed, and puts it in no second live region', () => {
    vi.useFakeTimers();
    const { container } = render(<Toaster />);
    act(() => { notify.error('Không gửi được lệnh'); });
    act(() => { vi.advanceTimersByTime(60_000); });
    expect(screen.getByRole('alert').textContent).toContain('Không gửi được lệnh');
    expect(container.querySelectorAll('[aria-live]')).toHaveLength(0);
    fireEvent.click(screen.getByRole('button', { name: 'Đóng thông báo' }));
    expect(screen.queryByRole('alert')).toBeNull();
  });
});
