import { AxiosError, type AxiosResponse } from 'axios';
import { describe, expect, it } from 'vitest';
import { extractFrappeError } from './doctype.api';

function axiosErr(data: unknown, status = 417): AxiosError {
  const err = new AxiosError('fail');
  err.response = { data, status, statusText: '', headers: {}, config: {} as never } as AxiosResponse;
  return err;
}

describe('extractFrappeError', () => {
  it('translates a Postgres UniqueViolation without echoing the CCCD value', () => {
    const msg = extractFrappeError(
      axiosErr({
        exception:
          'psycopg2.errors.UniqueViolation: duplicate key value violates unique constraint "tabPAAMS Lessee_cccd_key"\nDETAIL:  Key (cccd)=(048123456789) already exists.',
      }),
    );
    expect(msg).toContain('Số CCCD đã tồn tại');
    expect(msg).not.toContain('048123456789');
  });

  it('handles Frappe UniqueValidationError in _server_messages without leaking values', () => {
    const msg = extractFrappeError(
      axiosErr({
        exc_type: 'UniqueValidationError',
        _server_messages: JSON.stringify([JSON.stringify({ message: 'Duplicate entry 048999 for key cccd' })]),
      }),
    );
    expect(msg).toContain('đã tồn tại');
    expect(msg).not.toContain('048999');
  });

  it('falls back to a generic duplicate message for unknown fields', () => {
    expect(extractFrappeError(axiosErr({ exception: 'psycopg2.errors.UniqueViolation: dup' }))).toContain('đã tồn tại');
  });

  it('translates PermissionError to Vietnamese', () => {
    const msg = extractFrappeError(
      axiosErr(
        { exc_type: 'PermissionError', exception: 'frappe.exceptions.PermissionError: No permission for PAAMS Land Lease' },
        403,
      ),
    );
    expect(msg.startsWith('Bạn không có quyền')).toBe(true);
    expect(msg).not.toMatch(/No permission/);
  });

  it('translates "does not have doctype access"', () => {
    const msg = extractFrappeError(
      axiosErr({
        _server_messages: JSON.stringify([
          JSON.stringify({ message: 'User lanhdao@x does not have doctype access via role permission for document Location' }),
        ]),
      }),
    );
    expect(msg.startsWith('Bạn không có quyền')).toBe(true);
    expect(msg).not.toContain('lanhdao@x');
  });

  it('keeps other messages and fallbacks unchanged', () => {
    expect(
      extractFrappeError(axiosErr({ _server_messages: JSON.stringify([JSON.stringify({ message: '<b>Thiếu</b> trường' })]) })),
    ).toBe('Thiếu trường');
    expect(extractFrappeError(axiosErr({}, 500))).toBe('Thao tác thất bại. Vui lòng thử lại.');
    expect(extractFrappeError(new Error('boom'))).toBe('boom');
  });
});
