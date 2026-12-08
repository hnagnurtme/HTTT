import type { ReactNode } from 'react';
import { CheckmarkOutline, ErrorOutline, Information, Warning } from '@carbon/icons-react';
import { cn } from '@/lib/utils';
import { useTr } from '@/i18n/use-tr';

const TONES = {
  danger: { box: 'border-l-danger-solid [&>svg]:text-danger', Icon: ErrorOutline },
  success: { box: 'border-l-success-solid [&>svg]:text-success', Icon: CheckmarkOutline },
  warning: { box: 'border-l-warning-solid [&>svg]:text-warning', Icon: Warning },
  info: { box: 'border-l-info-solid [&>svg]:text-info', Icon: Information },
} as const;

/**
 * An inline message: the surface with a hairline, a 3 px rule and the icon in the tone's colour, the
 * text in foreground ink (no tinted box). `danger` is announced (`role=alert`).
 */
export function Alert({
  tone = 'info',
  title,
  children,
  action,
  className,
}: {
  tone?: keyof typeof TONES;
  title: ReactNode;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  const tr = useTr();
  const { box, Icon } = TONES[tone];
  return (
    <div role={tone === 'danger' ? 'alert' : 'status'} className={cn('flex items-start gap-2 rounded-control border border-l-3 bg-card px-3 py-2.5 text-label text-foreground', box, className)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">
        <div className="font-medium">{tr(title)}</div>
        {children && <div className="mt-0.5 text-foreground-secondary">{tr(children)}</div>}
      </div>
      {action}
    </div>
  );
}
