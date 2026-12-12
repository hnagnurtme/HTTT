import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Add, TrashCan } from '@carbon/icons-react';
import { aiChatApi } from '@/api/ai-chat.api';
import { Button, Card, CardBody, CardHeader, IconButton, PageHeader } from '@/shared/ui';
import { ChatPanel } from '@/features/ai/components/ChatPanel';
import { GatewayStatusBar } from '@/features/ai/components/GatewayStatusBar';

export default function AiChatPage() {
  const qc = useQueryClient();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

  const { data: sessions = [], refetch: refetchSessions } = useQuery({
    queryKey: ['paams', 'ai-chat-sessions'],
    queryFn: () => aiChatApi.listSessions(),
  });

  const { data: gatewayStatus } = useQuery({
    queryKey: ['paams', 'ai-gateway-status'],
    queryFn: () => aiChatApi.getGatewayStatus(),
    staleTime: 30_000,
  });

  const handleDelete = async (sid: string) => {
    await aiChatApi.deleteSession(sid);
    if (activeSessionId === sid) setActiveSessionId(null);
    await qc.invalidateQueries({ queryKey: ['paams', 'ai-chat-sessions'] });
  };

  return (
    <div className="flex flex-col gap-4 lg:h-[calc(100dvh-9.5rem)]">
      <PageHeader
        description="Hỏi đáp dữ liệu thời gian thực trong DB và khung pháp lý 2026 theo đúng phân quyền vai trò và địa bàn."
        actions={
          <Button variant="primary" onClick={() => setActiveSessionId(null)}>
            <Add className="size-4" aria-hidden />
            <span>Hội thoại mới</span>
          </Button>
        }
      />

      <GatewayStatusBar />

      <div className="grid min-h-0 grid-cols-1 gap-4 lg:flex-1 lg:grid-cols-12 lg:grid-rows-1">
        <Card className="flex min-h-0 flex-col lg:col-span-4 xl:col-span-3">
          <CardHeader title="Lịch sử hỏi đáp" />
          <CardBody className="min-h-0 flex-1 space-y-1.5 overflow-y-auto p-2.5">
            {sessions.length === 0 ? (
              <div className="px-2 py-6 text-center text-caption text-muted-foreground">
                Chưa có phiên hỏi đáp nào. Hãy đặt câu hỏi đầu tiên.
              </div>
            ) : (
              sessions.map((s) => {
                const selected = s.name === activeSessionId;
                return (
                  <div
                    key={s.name}
                    className={`flex items-center justify-between gap-1 rounded-control border px-2.5 py-2 ${
                      selected ? 'border-border-strong bg-selected' : 'border-transparent hover:bg-sunken'
                    }`}
                  >
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-auto min-w-0 flex-1 justify-start truncate px-1 py-0.5 text-left font-normal"
                      onClick={() => setActiveSessionId(s.name)}
                    >
                      <span className="truncate text-label font-medium text-foreground">{s.title || s.name}</span>
                    </Button>
                    <IconButton
                      label="Xóa phiên hỏi đáp"
                      size="sm"
                      onClick={() => void handleDelete(s.name)}
                    >
                      <TrashCan className="size-3.5" />
                    </IconButton>
                  </div>
                );
              })
            )}
          </CardBody>
        </Card>

        <Card className="flex min-h-0 flex-col lg:col-span-8 xl:col-span-9">
          <CardBody className="flex min-h-96 flex-1 flex-col p-4 lg:min-h-0">
            <ChatPanel
              key={activeSessionId ?? 'new-session'}
              sessionId={activeSessionId}
              onSessionCreated={(sid) => {
                setActiveSessionId(sid);
                void refetchSessions();
              }}
              gatewayStatus={gatewayStatus}
            />
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
