import { type ReactElement } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ChatPanel } from './ChatPanel';

const mockUseAuth = vi.fn();
const mockAsk = vi.fn();

vi.mock('@/hooks/useAuth', () => ({
  useAuth: () => mockUseAuth(),
}));

vi.mock('@/api/ai-chat.api', () => ({
  aiChatApi: {
    ask: (...args: unknown[]) => mockAsk(...args),
    getSessionMessages: vi.fn(),
  },
}));

function renderPanel(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('ChatPanel role-scoped UI', () => {
  afterEach(() => {
    cleanup();
    mockAsk.mockReset();
  });

  it('shows asset-only suggestions for PAAMS Asset Officer and hides land prompts', () => {
    mockUseAuth.mockReturnValue({
      user: {
        id: 'csvc@xa-a.local',
        email: 'csvc@xa-a.local',
        fullName: 'Cán bộ CSVC',
        roles: ['PAAMS Asset Officer'],
        primaryRole: 'PAAMS Asset Officer',
        locations: [{ id: 'Thon 1', name: 'Thon 1' }],
        defaultLocation: 'Thon 1',
      },
    });

    renderPanel(<ChatPanel sessionId={null} />);

    expect(screen.getByText(/Công trình nào đang xuống cấp nghiêm trọng/)).toBeTruthy();
    expect(screen.queryByText(/THUA-00030/)).toBeNull();
  });

  it('renders Access_Denied alert properly when guard blocks request', async () => {
    mockUseAuth.mockReturnValue({
      user: {
        id: 'diachinh@xa-a.local',
        email: 'diachinh@xa-a.local',
        fullName: 'Cán bộ Địa chính',
        roles: ['PAAMS Land Officer'],
        primaryRole: 'PAAMS Land Officer',
        locations: [{ id: 'Thon 1', name: 'Thon 1' }],
        defaultLocation: 'Thon 1',
      },
    });

    mockAsk.mockResolvedValueOnce({
      session_id: 'AICHAT-2026-00001',
      status: 'Access_Denied',
      source: 'Guardrail',
      answer_markdown: 'Yêu cầu vượt phạm vi địa bàn.',
      structured_cards: [],
      citations: [],
      tools_called: [],
      served_by_model: 'policy-guard-v1',
      failover_trace: [],
      deployment_mode: 'cloud_hybrid',
      pii_masked_count: 0,
      latency_ms: 12,
    });

    renderPanel(<ChatPanel sessionId={null} />);

    expect(screen.getByText(/THUA-00030/)).toBeTruthy();
    const input = screen.getByPlaceholderText(/Nhập câu hỏi/);
    fireEvent.change(input, { target: { value: 'Thôn 2 ai thuê?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Gửi' }));

    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.getByText('Yêu cầu vượt phạm vi địa bàn.')).toBeTruthy();
    await waitFor(() => expect(mockAsk).toHaveBeenCalledTimes(1));
  });
});
