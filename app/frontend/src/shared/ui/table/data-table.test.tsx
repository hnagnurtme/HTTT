import { cleanup, fireEvent, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/test/render';
import { DataTable } from './data-table';
import type { TableColumn } from './column-def';
import { tableStateOf, type TableState } from './table-state';

interface Row { id: string; name: string; count: number }
const rows: Row[] = [{ id: 'a', name: 'ATOM', count: 3 }, { id: 'b', name: 'BACNET', count: 12 }];
const columns: TableColumn<Row>[] = [
  { id: 'name', header: 'Tên', cell: (r) => r.name },
  { id: 'count', header: 'Điểm đo', kind: 'number', cell: (r) => r.count },
  { id: 'actions', header: 'Thao tác', kind: 'actions', cell: () => 'x' },
];
const mount = (state: TableState, onRetry = vi.fn()) =>
  renderWithProviders(<DataTable label="Bảng" columns={columns} rows={rows} getRowId={(r) => r.id} state={state} onRetry={onRetry} />);

describe('tableStateOf', () => {
  const base = { isPending: false, isFetching: false, isError: false, hasData: true, rowCount: 0, hasFilters: false };
  it.each([
    [{ ...base, isPending: true, hasData: false }, 'loading'],
    [{ ...base, rowCount: 5, isFetching: true }, 'reloading'],
    [{ ...base, rowCount: 5 }, 'ready'],
    [base, 'empty'],
    [{ ...base, hasFilters: true }, 'no-results'],
    [{ ...base, isError: true, hasData: false }, 'error'],
    [{ ...base, isError: true, rowCount: 5 }, 'ready'],
    [{ ...base, isError: true, hasFilters: true }, 'no-results'],
    [{ ...base, isError: true }, 'empty'],
  ] as const)('%o -> %s', (input, expected) => {
    expect(tableStateOf(input)).toBe(expected);
  });
});

describe('DataTable', () => {
  afterEach(cleanup);

  it('ready: rows, numbers end-aligned, actions column last and sticky', () => {
    mount('ready');
    expect(screen.getAllByRole('row')).toHaveLength(3);
    const headers = screen.getAllByRole('columnheader');
    expect(headers.at(-1)?.textContent).toBe('Thao tác');
    expect(headers.at(-1)?.className).toContain('md:sticky');
    expect(screen.getByText('12').className).toContain('text-right');
  });

  it('loading: skeleton rows, busy, no data', () => {
    mount('loading');
    expect(screen.getByRole('table').getAttribute('aria-busy')).toBe('true');
    expect(screen.queryByText('ATOM')).toBeNull();
  });

  it('reloading: keeps the rows and shows a progress bar', () => {
    mount('reloading');
    expect(screen.getByText('ATOM')).toBeTruthy();
    expect(screen.getByRole('progressbar', { name: 'Đang tải lại' })).toBeTruthy();
  });

  it('empty and no-results say different things', () => {
    mount('empty');
    expect(screen.getByText('Chưa có dữ liệu')).toBeTruthy();
    cleanup();
    mount('no-results');
    expect(screen.getByText('Không có kết quả')).toBeTruthy();
  });

  it('error: an alert with a retry', () => {
    const onRetry = vi.fn();
    mount('error', onRetry);
    expect(screen.getByRole('alert')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Thử lại' }));
    expect(onRetry).toHaveBeenCalled();
  });
});
