import { type FormEvent, type ReactNode, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, Bot, Document, Launch, Location, Locked, Security } from '@carbon/icons-react';
import {
  aiChatApi,
  type ChatAskResponse,
  type ChatCitation,
  type ChatSessionMessage,
  type GatewayStatusResponse,
  type StructuredCard,
} from '@/api/ai-chat.api';
import { extractFrappeError } from '@/api/doctype.api';
import { useAuth } from '@/hooks/useAuth';
import { Alert, Badge, Button, Card, CardBody, CardHeader, Chip, ChipGroup, Input } from '@/shared/ui';

function buildRoleSuggestions(
  roles: string[],
  contextDoctype?: string | null,
  contextName?: string | null,
): string[] {
  const set = new Set(roles);
  const isAdminOrLeader = set.has('PAAMS Admin') || set.has('PAAMS Leader') || set.has('System Manager');
  const isLand = isAdminOrLeader || set.has('PAAMS Land Officer');
  const isAsset = isAdminOrLeader || set.has('PAAMS Asset Officer');

  const out: string[] = [];
  if (contextDoctype && contextName) {
    out.push(`Tóm tắt tình trạng và số liệu liên quan của ${contextName}`);
  }
  if (isLand) {
    out.push('Có bao nhiêu thửa đất công ích trên địa bàn tôi phụ trách?');
    out.push('Hợp đồng nào đang có kỳ thu tiền thuê quá hạn?');
    out.push('Đất công ích cho thuê tối đa mấy năm và đấu giá mấy người hợp lệ?');
  }
  if (isAsset && !isLand) {
    out.push('Công trình nào đang xuống cấp nghiêm trọng hoặc bảo trì trễ hạn?');
    out.push('Thống kê sự cố tài sản công đang mở');
    out.push('Kiểm kê định kỳ tài sản công và lịch bảo trì quy định thế nào?');
  }
  if (isAdminOrLeader) {
    out.push('Thống kê KPI quỹ đất 5%, công nợ thuê đất và tài sản công');
  }
  return out.slice(0, 4);
}

// Single * or _ italicise only at word edges, so field names like collection_rate_pct stay intact.
const INLINE_TOKEN = /(\*\*[^*]+\*\*|`[^`]+`|(?<![\w*])\*[^*\s][^*]*\*(?![\w*])|(?<!\w)_[^_\s][^_]*_(?!\w)|\[E\d+\])/g;

/** Inline markdown the model uses: **bold**, *italic* / _italic_, `code` and [E1] citation tags. Text only, never HTML. */
function renderInline(text: string): ReactNode[] {
  return text.split(INLINE_TOKEN).map((part, pos) => {
    const key = `seg-${pos}-${part.slice(0, 12)}`;
    if (part.length > 4 && part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={key} className="font-semibold text-foreground">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.length > 2 && part.startsWith('`') && part.endsWith('`')) {
      return (
        <code key={key} className="rounded-inner bg-sunken px-1 font-mono text-caption">
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.length > 2 && ((part.startsWith('*') && part.endsWith('*')) || (part.startsWith('_') && part.endsWith('_')))) {
      return <em key={key}>{part.slice(1, -1)}</em>;
    }
    if (/^\[E\d+\]$/.test(part)) {
      return (
        <span
          key={key}
          className="mx-0.5 inline-flex items-center rounded-inner border border-border-strong bg-sunken px-1 py-0 text-caption font-medium text-foreground"
        >
          {part}
        </span>
      );
    }
    return part;
  });
}

const HEADING_CLASS = ['', 'text-heading', 'text-subheading', 'text-subheading', 'text-body', 'text-body', 'text-body'] as const;

/**
 * A small, safe markdown subset for assistant answers: headings (#..######), bullet and
 * numbered lists (indent nests one level), horizontal rules and the inline marks above.
 * Everything renders as React text, so model output can never inject markup.
 */
function SafeMarkdownLines({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div className="space-y-1.5 text-body text-foreground">
      {lines.map((line, lineNo) => {
        const trimmed = line.trim();
        if (!trimmed) return null;
        const key = `ln-${lineNo}-${trimmed.slice(0, 16)}`;
        const isNested = /^\s{2,}/.test(line);
        const heading = /^(#{1,6})\s+(.*)$/.exec(trimmed);
        if (heading) {
          return (
            <p key={key} className={`m-0 pt-2 font-semibold first:pt-0 ${HEADING_CLASS[heading[1].length]}`}>
              {renderInline(heading[2].replace(/\s*#+$/, ''))}
            </p>
          );
        }
        if (/^([-*_])(\s*\1){2,}$/.test(trimmed)) {
          return <hr key={key} className="my-2 border-border" />;
        }
        const bullet = /^[-*+]\s+(.*)$/.exec(trimmed);
        if (bullet) {
          return (
            <div key={key} className={`flex items-start gap-2 ${isNested ? 'pl-5' : ''}`}>
              <span className="mt-1.5 size-1.5 shrink-0 rounded-pill bg-foreground-secondary" aria-hidden />
              <span className="min-w-0 flex-1">{renderInline(bullet[1])}</span>
            </div>
          );
        }
        const numbered = /^(\d+)[.)]\s+(.*)$/.exec(trimmed);
        if (numbered) {
          return (
            <div key={key} className={`flex items-start gap-2 ${isNested ? 'pl-5' : ''}`}>
              <span className="min-w-4 shrink-0 text-foreground-secondary tabular-nums">{numbered[1]}.</span>
              <span className="min-w-0 flex-1">{renderInline(numbered[2])}</span>
            </div>
          );
        }
        return (
          <p key={key} className="m-0">
            {renderInline(trimmed)}
          </p>
        );
      })}
    </div>
  );
}

function StructuredCardGrid({ cards, onOpenRoute }: { cards: StructuredCard[]; onOpenRoute: (route: string) => void }) {
  if (!cards.length) return null;
  return (
    <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
      {cards.map((card) => (
        <Card key={`${card.evidence_id}-${card.name}`} className="bg-background">
          <CardHeader
            title={<span className="truncate">{`[${card.evidence_id}] ${card.title}`}</span>}
            actions={
              card.route ? (
                <Button size="sm" variant="ghost" onClick={() => onOpenRoute(card.route)}>
                  <span>Mở</span>
                  <Launch className="size-3.5" aria-hidden />
                </Button>
              ) : undefined
            }
          />
          <CardBody className="space-y-1 py-2.5">
            {card.items.map((item) => (
              <div key={`${card.evidence_id}-${item.label}`} className="flex items-baseline justify-between gap-2 text-caption">
                <span className="text-muted-foreground">{item.label}</span>
                <span className="text-right font-medium text-foreground">{item.value}</span>
              </div>
            ))}
          </CardBody>
        </Card>
      ))}
    </div>
  );
}

function CitationStrip({ citations, onOpenRoute }: { citations: ChatCitation[]; onOpenRoute: (route: string) => void }) {
  if (!citations.length) return null;
  return (
    <div className="space-y-1.5 border-t pt-2">
      <div className="flex items-center gap-1.5 text-caption font-medium text-muted-foreground">
        <Document className="size-3.5" aria-hidden />
        <span>Nguồn dữ liệu & Trích dẫn</span>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {citations.map((c) => (
          <Button
            key={`${c.id}-${c.name}-${c.page ?? 0}`}
            size="sm"
            variant="default"
            onClick={() => onOpenRoute(c.route)}
          >
            <span>{`[${c.id}] ${c.label}`}</span>
            <Launch className="size-3" aria-hidden />
          </Button>
        ))}
      </div>
    </div>
  );
}

function AssistantMessageView({
  msg,
  onOpenRoute,
}: {
  msg: ChatSessionMessage;
  onOpenRoute: (route: string) => void;
}) {
  const isDenied = msg.status === 'Access_Denied';
  const isWarn = msg.status === 'Out_Of_Scope' || msg.status === 'Refused' || msg.status === 'Fallback';

  return (
    <div className="space-y-2.5 rounded-surface border bg-card p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Bot className="size-4 text-foreground-secondary" aria-hidden />
          <span className="text-label font-semibold text-foreground">Trợ lý PAAMS</span>
          {msg.status === 'Success' && (
            <Badge tone="ok" variant="status">
              Đã xác thực
            </Badge>
          )}
          {msg.status === 'Access_Denied' && (
            <Badge tone="crit" variant="solid">
              Bị chặn quyền
            </Badge>
          )}
          {msg.status === 'Out_Of_Scope' && (
            <Badge tone="warn" variant="solid">
              Ngoài phạm vi
            </Badge>
          )}
          {msg.status === 'Refused' && (
            <Badge tone="warn" variant="status">
              Thiếu căn cứ
            </Badge>
          )}
          {msg.status === 'Fallback' && (
            <Badge tone="info" variant="label">
              CSDL trực tiếp
            </Badge>
          )}
        </div>
        {msg.served_by_model && (
          <span className="text-caption text-muted-foreground">
            {msg.served_by_model}
            {msg.latency_ms ? ` · ${msg.latency_ms} ms` : ''}
          </span>
        )}
      </div>

      {isDenied ? (
        <Alert tone="danger" title="Yêu cầu bị chặn theo phân quyền">
          {msg.content}
        </Alert>
      ) : isWarn ? (
        <Alert tone="warning" title={msg.status === 'Fallback' ? 'Dữ liệu xác thực từ CSDL' : 'Thông báo kiểm soát'}>
          <SafeMarkdownLines content={msg.content} />
        </Alert>
      ) : (
        <SafeMarkdownLines content={msg.content} />
      )}

      {msg.structured_cards && msg.structured_cards.length > 0 && (
        <StructuredCardGrid cards={msg.structured_cards} onOpenRoute={onOpenRoute} />
      )}
      {msg.citations && msg.citations.length > 0 && (
        <CitationStrip citations={msg.citations} onOpenRoute={onOpenRoute} />
      )}
    </div>
  );
}

export function ChatPanel({
  sessionId,
  onSessionCreated,
  contextDoctype,
  contextName,
  gatewayStatus,
  compact = false,
}: {
  sessionId: string | null;
  onSessionCreated?: (sid: string) => void;
  contextDoctype?: string | null;
  contextName?: string | null;
  gatewayStatus?: GatewayStatusResponse | null;
  compact?: boolean;
}) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [localMessages, setLocalMessages] = useState<ChatSessionMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  const sessionQuery = useQuery({
    queryKey: ['paams', 'ai-chat-messages', sessionId],
    queryFn: () => aiChatApi.getSessionMessages(sessionId!),
    enabled: Boolean(sessionId),
  });

  const messages = sessionId ? (sessionQuery.data?.messages ?? localMessages) : localMessages;

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: 'smooth' });
  }, [messages.length, loading]);

  const roleLabel =
    gatewayStatus?.user_scope?.primary_role_label ?? user?.primaryRole ?? 'Cán bộ PAAMS';
  const locList = gatewayStatus?.user_scope?.allowed_locations ?? user?.locations?.map((l) => l.name) ?? [];
  const locFull = locList.length > 0 ? locList.join(', ') : 'Toàn địa bàn được cấp quyền';
  // Danh sách thôn dài làm tràn khung: chỉ hiện vài tên đầu, đủ danh sách nằm ở tooltip
  const LOC_PREVIEW = 3;
  const locLabel =
    locList.length > LOC_PREVIEW
      ? `${locList.slice(0, LOC_PREVIEW).join(', ')} và ${locList.length - LOC_PREVIEW} thôn khác`
      : locFull;

  const suggestions = buildRoleSuggestions(user?.roles ?? [], contextDoctype, contextName);

  const handleOpenRoute = (route: string) => {
    if (!route) return;
    if (/^https?:\/\//i.test(route)) {
      window.open(route, '_blank', 'noopener,noreferrer');
      return;
    }
    navigate(route);
  };

  const sendQuestion = async (rawText: string) => {
    const q = rawText.trim();
    if (!q || loading) return;
    setErrorMsg(null);
    setInput('');
    const userMsg: ChatSessionMessage = {
      role: 'User',
      status: 'Success',
      source: 'Guardrail',
      content: q,
    };
    const nextList = [...messages, userMsg];
    setLocalMessages(nextList);
    if (sessionId) {
      qc.setQueryData(['paams', 'ai-chat-messages', sessionId], (prev: { session_id: string; title: string; user: string; messages: ChatSessionMessage[] } | undefined) =>
        prev ? { ...prev, messages: nextList } : prev,
      );
    }
    setLoading(true);
    try {
      const resp: ChatAskResponse = await aiChatApi.ask({
        message: q,
        session_id: sessionId,
        context_doctype: contextDoctype,
        context_name: contextName,
      });
      const assistantMsg: ChatSessionMessage = {
        role: 'Assistant',
        status: resp.status,
        source: resp.source,
        served_by_model: resp.served_by_model,
        tools_called: resp.tools_called,
        citations: resp.citations,
        structured_cards: resp.structured_cards,
        footprint_id: resp.footprint_id,
        latency_ms: resp.latency_ms,
        content: resp.answer_markdown,
      };
      const completedList = [...nextList, assistantMsg];
      setLocalMessages(completedList);
      if (resp.session_id) {
        qc.setQueryData(['paams', 'ai-chat-messages', resp.session_id], {
          session_id: resp.session_id,
          title: q.slice(0, 120),
          user: user?.id ?? '',
          messages: completedList,
        });
        if (resp.session_id !== sessionId) {
          onSessionCreated?.(resp.session_id);
        }
      }
    } catch (err) {
      setErrorMsg(extractFrappeError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void sendQuestion(input);
  };

  const displayError = errorMsg ?? (sessionQuery.isError ? extractFrappeError(sessionQuery.error) : null);

  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-control border bg-sunken px-3 py-2 text-caption">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="info" variant="label">
            <Security className="size-3" aria-hidden />
            {`Vai trò: ${roleLabel}`}
          </Badge>
          <span title={locFull} className="max-w-full min-w-0">
            <Badge tone="neutral" variant="label">
              <Location className="size-3 shrink-0" aria-hidden />
              <span className="truncate">{`Địa bàn: ${locLabel}`}</span>
            </Badge>
          </span>
        </div>
        <span className="inline-flex items-center gap-1 text-muted-foreground">
          <Locked className="size-3" aria-hidden />
          <span>Chỉ dùng dữ liệu dự án · Che PII tự động</span>
        </span>
      </div>

      <div className={compact ? 'min-h-0 flex-1 space-y-3 overflow-y-auto pr-1' : 'min-h-80 flex-1 space-y-3 overflow-y-auto pr-1'}>
        {sessionQuery.isLoading ? (
          <div className="py-8 text-center text-label text-muted-foreground">Đang tải lịch sử hội thoại...</div>
        ) : messages.length === 0 ? (
          <Card>
            <CardBody className="space-y-3">
              <div className="flex items-center gap-2 text-body font-medium text-foreground">
                <Bot className="size-4 text-foreground-secondary" aria-hidden />
                <span>Hỏi đáp dữ liệu nội bộ PAAMS & Pháp luật 2026</span>
              </div>
              <p className="m-0 text-label text-muted-foreground">
                Mọi câu trả lời đều đối chiếu trực tiếp từ cơ sở dữ liệu và tài liệu được phân quyền của bạn. Câu hỏi ngoài phạm vi hoặc vượt quyền sẽ bị chặn tự động.
              </p>
              <ChipGroup label="Gợi ý câu hỏi theo vai trò">
                {suggestions.map((s) => (
                  <Chip key={s} onClick={() => void sendQuestion(s)}>
                    {s}
                  </Chip>
                ))}
              </ChipGroup>
            </CardBody>
          </Card>
        ) : (
          messages.map((m, pos) =>
            m.role === 'User' ? (
              <div key={`u-${pos}-${m.content.slice(0, 16)}`} className="flex justify-end">
                <div className="max-w-xl rounded-surface border border-border-strong bg-selected px-3.5 py-2.5 text-body text-foreground">
                  {m.content}
                </div>
              </div>
            ) : (
              <AssistantMessageView key={`a-${pos}-${m.footprint_id ?? m.content.slice(0, 16)}`} msg={m} onOpenRoute={handleOpenRoute} />
            ),
          )
        )}
        {loading && (
          <div className="rounded-surface border bg-card px-3.5 py-2.5 text-label text-muted-foreground">
            Đang kiểm tra phân quyền, truy vấn dữ liệu và đối chiếu trích dẫn...
          </div>
        )}
        <div ref={endRef} />
      </div>

      {displayError && (
        <Alert tone="danger" title="Không gửi được câu hỏi">
          {displayError}
        </Alert>
      )}

      <form onSubmit={handleSubmit} className="flex items-center gap-2 border-t pt-3">
        <div className="min-w-0 flex-1">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Nhập câu hỏi về thửa đất, người thuê, công nợ, tài sản, quy định..."
            disabled={loading}
          />
        </div>
        <Button type="submit" variant="primary" isLoading={loading} disabled={!input.trim() || loading}>
          <span>Gửi</span>
          <ArrowRight className="size-4" aria-hidden />
        </Button>
      </form>
    </div>
  );
}
