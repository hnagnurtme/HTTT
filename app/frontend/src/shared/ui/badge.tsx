import type { ReactNode } from 'react';
import { ArrowDownRight, ArrowUpRight } from '@carbon/icons-react';
import { cn } from '@/lib/utils';
import { useTr } from '@/i18n/use-tr';

/** Status names: ok, warn, crit, off, maint, info. `neutral` is a plain label. */
export type BadgeTone = 'ok' | 'warn' | 'crit' | 'off' | 'maint' | 'info' | 'neutral';

/**
 * How a badge carries its meaning (plans/261126-1706-ui-cloudflare-style D4). No pale text on a pale
 * tint anywhere:
 *   status  a coloured dot and the word in foreground ink (a state in a list: "● Trực tuyến")
 *   solid   the status fill with its own text colour (a level that needs action: "Nghiêm trọng")
 *   label   an outlined grey pill (a fact or tag: "Mới", "MQTT", a count)
 */
export type BadgeVariant = 'status' | 'solid' | 'label';

const DOT: Record<BadgeTone, string> = {
  ok: 'bg-success-solid', warn: 'bg-warning-solid', crit: 'bg-danger-solid', off: 'bg-neutral-solid',
  maint: 'bg-maint-solid', info: 'bg-info-solid', neutral: 'bg-neutral-solid',
};
const SOLID: Record<BadgeTone, string> = {
  ok: 'bg-success-solid text-success-foreground', warn: 'bg-warning-solid text-warning-foreground', crit: 'bg-danger-solid text-danger-foreground',
  off: 'bg-neutral-solid text-neutral-foreground', maint: 'bg-maint-solid text-maint-foreground', info: 'bg-info-solid text-info-foreground',
  neutral: 'bg-foreground text-background',
};

export function Badge({
  tone = 'neutral',
  variant,
  children,
  className,
}: {
  tone?: BadgeTone;
  /** Defaults to `label` for neutral, `status` for a status tone. */
  variant?: BadgeVariant;
  /** A plain string is translated (`useTr`), so callers pass Vietnamese. */
  children: ReactNode;
  /** Kept for old call sites; a status badge always has its dot. */
  hasDot?: boolean;
  className?: string;
}) {
  const tr = useTr();
  const kind = variant ?? (tone === 'neutral' ? 'label' : 'status');
  if (kind === 'status') {
    return (
      <span className={cn('inline-flex items-center gap-1.5 text-label font-medium whitespace-nowrap text-foreground', className)}>
        <span className={cn('size-2 shrink-0 rounded-pill', DOT[tone])} aria-hidden />
        {tr(children)}
      </span>
    );
  }
  return (
    <span
      className={cn(
        'inline-flex h-5.5 items-center gap-1 rounded-pill px-2 text-caption whitespace-nowrap',
        kind === 'solid' ? cn('font-semibold', SOLID[tone]) : 'border border-border-strong font-medium text-foreground-secondary',
        className,
      )}
    >
      {tr(children)}
    </span>
  );
}

/**
 * A change against a previous period: coloured text and an arrow, no background (Cloudflare
 * "↘ 36.4%"). `isGood` says whether this direction is good news, which sets the colour.
 */
export function Delta({ value, direction, isGood, className }: { value: ReactNode; direction: 'up' | 'down'; isGood: boolean; className?: string }) {
  const Arrow = direction === 'up' ? ArrowUpRight : ArrowDownRight;
  return (
    <span className={cn('inline-flex items-center gap-0.5 text-label font-medium tabular-nums', isGood ? 'text-success' : 'text-danger', className)}>
      <Arrow className="size-3.5" aria-hidden />
      <span className="sr-only">{direction === 'up' ? 'tăng' : 'giảm'} </span>
      {value}
    </span>
  );
}
