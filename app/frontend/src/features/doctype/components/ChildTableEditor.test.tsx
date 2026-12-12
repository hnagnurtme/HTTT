import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react';
import { useForm } from 'react-hook-form';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/test/render';
import type { FrappeDocField } from '@/types/frappe.types';
import { ChildTableEditor } from './ChildTableEditor';

vi.mock('@/api/doctype.api', async (orig) => {
  const actual: Record<string, unknown> & { doctypeApi: object } = await orig();
  return {
    ...actual,
    doctypeApi: {
      ...actual.doctypeApi,
      getMeta: () => Promise.resolve({
        name: 'PAAMS Auction Bidder',
        fields: [
          { fieldname: 'ho_ten', label: 'Họ tên', fieldtype: 'Data', reqd: 0 },
          { fieldname: 'gia_tra_cao_nhat', label: 'Giá trả cao nhất', fieldtype: 'Currency' },
          { fieldname: 'sec', fieldtype: 'Section Break' },
          { fieldname: 'auto', label: 'Tự sinh', fieldtype: 'Data', read_only: 1 },
        ],
      }),
    },
  };
});

const tableField = { fieldname: 'bidders', label: 'Bidders', fieldtype: 'Table', options: 'PAAMS Auction Bidder' } as FrappeDocField;

const holder: { get: () => Record<string, unknown> } = { get: () => ({}) };

function Harness({ disabled = false, initial = [] as Record<string, unknown>[] }) {
  const form = useForm<Record<string, unknown>>({ defaultValues: { bidders: initial } });
  holder.get = form.getValues;
  return <ChildTableEditor field={tableField} control={form.control} disabled={disabled} />;
}

describe('ChildTableEditor', () => {
  afterEach(cleanup);

  it('adds and removes rows, skipping layout and read-only child fields', async () => {
    renderWithProviders(<Harness />);
    await screen.findByText(/Chưa có dòng nào/);
    fireEvent.click(screen.getByRole('button', { name: /Thêm dòng/ }));
    expect(await screen.findAllByTestId('child-row')).toHaveLength(1);
    expect(screen.queryByText('Tự sinh')).toBeNull();
    fireEvent.change(screen.getByLabelText(/Họ tên/), { target: { value: 'Nguyen A' } });
    await waitFor(() => expect((holder.get().bidders as { ho_ten: string }[])[0].ho_ten).toBe('Nguyen A'));
    fireEvent.click(screen.getByRole('button', { name: 'Xóa dòng 1' }));
    await waitFor(() => expect(screen.queryAllByTestId('child-row')).toHaveLength(0));
  });

  it('hides add/remove controls when disabled', async () => {
    renderWithProviders(<Harness disabled initial={[{ ho_ten: 'B' }]} />);
    await screen.findAllByTestId('child-row');
    expect(screen.queryByRole('button', { name: /Thêm dòng/ })).toBeNull();
    expect(screen.queryByRole('button', { name: /Xóa dòng/ })).toBeNull();
  });
});
