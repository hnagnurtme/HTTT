import { useQuery } from '@tanstack/react-query';
import { Locked, Renew, Security } from '@carbon/icons-react';
import { aiChatApi, type GatewayTierStatus } from '@/api/ai-chat.api';
import { Badge, type BadgeTone, IconButton } from '@/shared/ui';

const TIER_TONE: Record<GatewayTierStatus['status'], BadgeTone> = {
  ACTIVE: 'ok',
  STANDBY: 'info',
  COOLDOWN: 'warn',
  OFFLINE: 'crit',
  UNCONFIGURED: 'off',
};

const TIER_LABEL: Record<GatewayTierStatus['status'], string> = {
  ACTIVE: 'Đang chạy',
  STANDBY: 'Dự phòng',
  COOLDOWN: 'Chờ hồi',
  OFFLINE: 'Ngoại tuyến',
  UNCONFIGURED: 'Chưa cấu hình',
};

export function GatewayStatusBar({ compact = false }: { compact?: boolean }) {
  const { data, isFetching, refetch } = useQuery({
    queryKey: ['paams', 'ai-gateway-status'],
    queryFn: () => aiChatApi.getGatewayStatus(),
    staleTime: 30_000,
  });

  if (!data) return null;

  const isLocal = data.deployment_mode === 'on_premise';

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-control border bg-card px-3 py-2 text-caption text-foreground">
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 font-medium">
          <Security className="size-3.5 text-foreground-secondary" aria-hidden />
          <span>{isLocal ? 'Chế độ: On-Premise Local' : 'Chế độ: Cloud Hybrid'}</span>
        </span>
        {data.lock_on_premise && (
          <Badge tone="info" variant="label">
            <Locked className="size-3" aria-hidden />
            Khóa nội bộ
          </Badge>
        )}
        <Badge tone={data.gateway_reachable ? 'ok' : 'warn'} variant="status">
          {data.gateway_reachable ? 'Gateway sẵn sàng' : 'Fallback DB trực tiếp'}
        </Badge>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {!compact &&
          data.tiers.map((t) => (
            <Badge key={`${t.tier}-${t.provider}-${t.model}`} tone={TIER_TONE[t.status]} variant="label">
              {`T${t.tier}: ${t.model} (${TIER_LABEL[t.status]})`}
            </Badge>
          ))}
        <IconButton
          label="Làm mới trạng thái AI Gateway"
          size="sm"
          onClick={() => void refetch()}
          disabled={isFetching}
        >
          <Renew className={isFetching ? 'size-3.5 animate-spin' : 'size-3.5'} />
        </IconButton>
      </div>
    </div>
  );
}
