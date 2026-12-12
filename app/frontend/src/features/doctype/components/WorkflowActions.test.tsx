import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/test/render';
import { WorkflowActions } from './WorkflowActions';

const getActions = vi.fn();
const applyAction = vi.fn();

vi.mock('@/api/doctype.api', async (orig) => {
  const actual = await orig<typeof import('@/api/doctype.api')>();
  return {
    ...actual,
    doctypeApi: {
      ...actual.doctypeApi,
      getWorkflowActions: (...a: unknown[]) => getActions(...a),
      applyWorkflowAction: (...a: unknown[]) => applyAction(...a),
    },
  };
});

const props = { doctype: 'PAAMS Land Lease', name: 'HD-1', dirty: false, onError: vi.fn(), onApplied: vi.fn() };

describe('WorkflowActions', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });
  afterEach(cleanup);

  it('renders nothing when the DocType has no workflow', async () => {
    getActions.mockResolvedValue({ has_workflow: false, state: null, actions: [] });
    renderWithProviders(<WorkflowActions {...props} />);
    await waitFor(() => expect(getActions).toHaveBeenCalled());
    expect(screen.queryByTestId('workflow-actions')).toBeNull();
  });

  it('shows the state and one button per allowed action, then applies the clicked one', async () => {
    getActions.mockResolvedValue({
      has_workflow: true,
      state: 'Chờ duyệt ký',
      actions: [
        { action: 'Phê duyệt & Ký HĐ', next_state: 'Hiệu lực' },
        { action: 'Trả lại sửa', next_state: 'Dự thảo' },
      ],
    });
    applyAction.mockResolvedValue({ name: 'HD-1', state: 'Hiệu lực', docstatus: 1 });
    renderWithProviders(<WorkflowActions {...props} />);

    expect(await screen.findByText('Chờ duyệt ký')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Phê duyệt & Ký HĐ' }));
    await waitFor(() => expect(applyAction).toHaveBeenCalledWith('PAAMS Land Lease', 'HD-1', 'Phê duyệt & Ký HĐ'));
    await waitFor(() => expect(props.onApplied).toHaveBeenCalled());
  });

  it('disables actions while the form has unsaved changes', async () => {
    getActions.mockResolvedValue({
      has_workflow: true,
      state: 'Dự thảo',
      actions: [{ action: 'Trình duyệt ký', next_state: 'Chờ duyệt ký' }],
    });
    renderWithProviders(<WorkflowActions {...props} dirty />);
    const btn = await screen.findByRole('button', { name: 'Trình duyệt ký' });
    expect((btn as HTMLButtonElement).disabled).toBe(true);
  });

  it('tells the user when no action is available for their role', async () => {
    getActions.mockResolvedValue({ has_workflow: true, state: 'Chờ duyệt ký', actions: [] });
    renderWithProviders(<WorkflowActions {...props} />);
    expect(await screen.findByText(/Không có hành động nào/)).toBeTruthy();
  });

  it('surfaces a backend error instead of failing silently', async () => {
    getActions.mockResolvedValue({
      has_workflow: true,
      state: 'Dự thảo',
      actions: [{ action: 'Trình duyệt ký', next_state: 'Chờ duyệt ký' }],
    });
    applyAction.mockRejectedValue(new Error('Không đủ quyền'));
    renderWithProviders(<WorkflowActions {...props} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Trình duyệt ký' }));
    await waitFor(() => expect(props.onError).toHaveBeenCalledWith('Không đủ quyền'));
  });
});
