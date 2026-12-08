import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Email } from '@carbon/icons-react';
import { renderWithProviders } from '@/test/render';
import { Alert, Badge, Button, Chip, EmptyState, Field, IconButton, Input, KpiCard, Modal, PageHeader, Pager, Segmented, Tabs } from '@/shared/ui';

afterEach(cleanup);

describe('Button', () => {
  it('is a plain button by default, so it never submits a form by accident', () => {
    render(<Button>Lưu</Button>);
    expect(screen.getByRole('button', { name: 'Lưu' }).getAttribute('type')).toBe('button');
  });

  it('blocks clicks and reports busy while loading', () => {
    const onClick = vi.fn();
    render(<Button isLoading onClick={onClick}>Lưu</Button>);
    const button = screen.getByRole<HTMLButtonElement>('button', { name: 'Lưu' });
    expect(button.disabled).toBe(true);
    expect(button.getAttribute('aria-busy')).toBe('true');
    fireEvent.click(button);
    expect(onClick).not.toHaveBeenCalled();
  });
});

describe('IconButton', () => {
  it('takes its accessible name from the label', () => {
    renderWithProviders(<IconButton label="Xoá thiết bị"><Email /></IconButton>);
    expect(screen.getByRole('button', { name: 'Xoá thiết bị' })).toBeTruthy();
  });
});

describe('Field', () => {
  it('labels its input and links the error to it', () => {
    render(<Field label="Email" error="Nhập email"><Input icon={<Email />} /></Field>);
    const input = screen.getByLabelText('Email');
    expect(input.getAttribute('aria-invalid')).toBe('true');
    const describedBy = input.getAttribute('aria-describedby');
    expect(describedBy && document.getElementById(describedBy)?.textContent).toBe('Nhập email');
  });

  it('shows the hint when there is no error', () => {
    render(<Field label="Tên" hint="Tối đa 64 ký tự"><Input /></Field>);
    expect(screen.getByLabelText('Tên').getAttribute('aria-invalid')).toBeNull();
    expect(screen.getByText('Tối đa 64 ký tự')).toBeTruthy();
  });
});

describe('Badge, Alert, EmptyState, PageHeader', () => {
  it('Badge says the status in words', () => {
    render(<Badge tone="crit" hasDot>Mất kết nối</Badge>);
    expect(screen.getByText('Mất kết nối')).toBeTruthy();
  });

  it('a danger Alert is announced', () => {
    render(<Alert tone="danger" title="Email hoặc mật khẩu không đúng." />);
    expect(screen.getByRole('alert').textContent).toContain('Email hoặc mật khẩu không đúng.');
  });

  it('EmptyState names what is missing and offers the action', () => {
    render(<EmptyState title="Chưa có thiết bị" action={<Button>Đăng ký</Button>} />);
    expect(screen.getByRole('heading', { name: 'Chưa có thiết bị' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Đăng ký' })).toBeTruthy();
  });

  it('PageHeader renders a heading only when given a title', () => {
    const { rerender } = render(<PageHeader description="Sổ đăng ký thiết bị" />);
    expect(screen.queryByRole('heading')).toBeNull();
    rerender(<PageHeader title="ATOM Env" />);
    expect(screen.getByRole('heading', { level: 1, name: 'ATOM Env' })).toBeTruthy();
  });
});

describe('Chip and Segmented', () => {
  it('Chip reports its state as pressed', () => {
    const onClick = vi.fn();
    render(<Chip isActive count={24} onClick={onClick}>Trực tuyến</Chip>);
    const chip = screen.getByRole('button', { name: /Trực tuyến/ });
    expect(chip.getAttribute('aria-pressed')).toBe('true');
    fireEvent.click(chip);
    expect(onClick).toHaveBeenCalled();
  });

  it('Segmented is a labelled single choice', () => {
    const onChange = vi.fn();
    render(<Segmented label="Khoảng thời gian" value="24h" onChange={onChange} options={[{ value: '24h', label: '24 giờ' }, { value: '7d', label: '7 ngày' }]} />);
    expect(screen.getByRole('radiogroup', { name: 'Khoảng thời gian' })).toBeTruthy();
    fireEvent.click(screen.getByRole('radio', { name: '7 ngày' }));
    expect(onChange).toHaveBeenCalledWith('7d');
  });
});

describe('Tabs', () => {
  it('shows the open tab and its count, and mounts the others on first visit', () => {
    const onChange = vi.fn();
    render(
      <Tabs
        value="a"
        onChange={onChange}
        tabs={[{ key: 'a', label: 'Thiết bị', count: 80, content: <p>bảng</p> }, { key: 'b', label: 'Gateway', content: <p>gw</p> }]}
      />,
    );
    expect(screen.getByRole('tab', { name: /Thiết bị/ }).getAttribute('aria-selected')).toBe('true');
    expect(screen.getByText('80')).toBeTruthy();
    expect(screen.queryByText('gw')).toBeNull();
  });
});

describe('Pager', () => {
  it('disables the directions that have no page', () => {
    renderWithProviders(<Pager summary="1-20" hasPrevious={false} hasNext onPrevious={vi.fn()} onNext={vi.fn()} />);
    expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Trang trước' }).disabled).toBe(true);
    expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Trang sau' }).disabled).toBe(false);
  });
});

describe('KpiCard', () => {
  it('links to its list when given a target', () => {
    renderWithProviders(<KpiCard label="Mất kết nối" value={12} to="/devices?status=offline" isAlert />);
    expect(screen.getByRole('link').getAttribute('href')).toBe('/devices?status=offline');
  });
});

describe('Modal', () => {
  it('is a named dialog with a close button', () => {
    renderWithProviders(<Modal open onOpenChange={vi.fn()} title="Đăng ký thiết bị">nội dung</Modal>);
    expect(screen.getByRole('dialog', { name: 'Đăng ký thiết bị' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Đóng' })).toBeTruthy();
  });
});
