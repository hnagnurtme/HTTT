import { cleanup, fireEvent, render, renderHook, act, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/test/render';
import { Pagination } from '../pagination';
import { pageNumbers } from '../pagination-pages';
import type { TableColumn } from './column-def';
import { DataTable } from './data-table';
import { FilterChips } from './filter-chips';
import { useColumnVisibility } from './use-column-visibility';

interface Row { id: string; name: string }
const columns: TableColumn<Row>[] = [
  { id: 'name', header: 'Tên', kind: 'identity', cell: (r) => r.name },
  { id: 'twin', header: 'Mẫu', cell: () => 'EM300' },
  { id: 'actions', header: 'Thao tác', kind: 'actions', cell: () => 'x' },
];

afterEach(cleanup);

describe('pageNumbers', () => {
  it('keeps the ends and one page either side, with gaps', () => {
    expect(pageNumbers(1, 3)).toEqual([1, 2, 3]);
    expect(pageNumbers(5, 10)).toEqual([1, 'gap', 4, 5, 6, 'gap', 10]);
  });
});

describe('Pagination', () => {
  it('marks the current page and moves by number or by arrow', () => {
    const onPageChange = vi.fn();
    renderWithProviders(<Pagination page={2} totalPages={5} summary="21–40 trong 90" onPageChange={onPageChange} />);
    expect(screen.getByRole('button', { name: 'Trang 2' }).getAttribute('aria-current')).toBe('page');
    fireEvent.click(screen.getByRole('button', { name: 'Trang 5' }));
    fireEvent.click(screen.getByRole('button', { name: 'Trang sau' }));
    expect(onPageChange.mock.calls).toEqual([[5], [3]]);
  });
});

describe('useColumnVisibility', () => {
  beforeEach(() => localStorage.clear());

  it('hides a column, remembers it per table, never offers identity or actions', () => {
    const { result } = renderHook(() => useColumnVisibility('t1', columns));
    expect(result.current.hideableColumns.map((c) => c.id)).toEqual(['twin']);
    act(() => result.current.toggle('twin'));
    expect(result.current.visibleColumns.map((c) => c.id)).toEqual(['name', 'actions']);
    const again = renderHook(() => useColumnVisibility('t1', columns));
    expect(again.result.current.hiddenIds).toEqual(['twin']);
  });
});

describe('FilterChips', () => {
  it('lists active filters, each removable, plus clear all', () => {
    const onRemove = vi.fn();
    const onClearAll = vi.fn();
    render(<FilterChips filters={[{ key: 'p', label: 'Giao thức: LoRaWAN', onRemove }]} onClearAll={onClearAll} />);
    fireEvent.click(screen.getByRole('button', { name: 'Bỏ lọc Giao thức: LoRaWAN' }));
    fireEvent.click(screen.getByRole('button', { name: 'Xoá bộ lọc' }));
    expect(onRemove).toHaveBeenCalled();
    expect(onClearAll).toHaveBeenCalled();
  });

  it('renders nothing without filters', () => {
    const { container } = render(<FilterChips filters={[]} onClearAll={vi.fn()} />);
    expect(container.innerHTML).toBe('');
  });
});

describe('DataTable on phones', () => {
  it('is stacked and labels each cell with its column', () => {
    renderWithProviders(<DataTable label="Bảng" columns={columns} rows={[{ id: 'a', name: 'ATOM' }]} getRowId={(r) => r.id} state="ready" />);
    expect(screen.getByRole('table').hasAttribute('data-stacked')).toBe(true);
    expect(screen.getByText('EM300').getAttribute('data-label')).toBe('Mẫu');
  });
});
