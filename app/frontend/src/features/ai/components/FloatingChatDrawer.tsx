import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Bot } from '@carbon/icons-react';
import { aiChatApi } from '@/api/ai-chat.api';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { Button } from '@/shared/ui';
import { ChatPanel } from './ChatPanel';
import { GatewayStatusBar } from './GatewayStatusBar';

function inferContextFromRoute(pathname: string, search: string): { doctype: string | null; name: string | null } {
  const params = new URLSearchParams(search);
  const q = params.get('search')?.trim() || null;
  if (!q) return { doctype: null, name: null };
  if (pathname.startsWith('/land-parcels')) return { doctype: 'PAAMS Land Parcel', name: q };
  if (pathname.startsWith('/land-leases')) return { doctype: 'PAAMS Land Lease', name: q };
  if (pathname.startsWith('/land-auctions')) return { doctype: 'PAAMS Land Auction', name: q };
  if (pathname.startsWith('/land-compliance')) return { doctype: 'PAAMS Land Violation', name: q };
  if (pathname.startsWith('/land-recovery')) return { doctype: 'PAAMS Land Recovery', name: q };
  return { doctype: null, name: null };
}

export function FloatingChatDrawer() {
  const [open, setOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const { pathname, search } = useLocation();

  const { data: gatewayStatus } = useQuery({
    queryKey: ['paams', 'ai-gateway-status'],
    queryFn: () => aiChatApi.getGatewayStatus(),
    enabled: open,
    staleTime: 30_000,
  });

  if (pathname.startsWith('/ai-chat')) {
    return null;
  }

  const ctx = inferContextFromRoute(pathname, search);

  return (
    <>
      <div className="fixed right-5 bottom-5 z-40">
        <Button
          variant="primary"
          className="rounded-pill shadow-floating"
          onClick={() => setOpen(true)}
        >
          <Bot className="size-4" aria-hidden />
          <span>Hỏi đáp AI PAAMS</span>
        </Button>
      </div>

      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="right" className="flex w-full max-w-2xl flex-col gap-3 p-4 sm:max-w-2xl">
          <SheetHeader className="border-b pb-3 text-left">
            <SheetTitle className="flex items-center gap-2 text-subheading">
              <Bot className="size-5" aria-hidden />
              <span>Trợ lý hỏi đáp dữ liệu nội bộ PAAMS</span>
            </SheetTitle>
            <SheetDescription>
              Hỏi đáp theo đúng phân quyền vai trò và địa bàn; không suy đoán ngoài dữ liệu dự án.
            </SheetDescription>
          </SheetHeader>
          <GatewayStatusBar compact />
          <div className="min-h-0 flex-1">
            <ChatPanel
              compact
              sessionId={sessionId}
              onSessionCreated={(sid) => setSessionId(sid)}
              contextDoctype={ctx.doctype}
              contextName={ctx.name}
              gatewayStatus={gatewayStatus}
            />
          </div>
        </SheetContent>
      </Sheet>
    </>
  );
}
