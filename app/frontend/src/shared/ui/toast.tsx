import { CheckmarkOutline, Close, ErrorOutline, Information, Warning } from '@carbon/icons-react';
import { useSyncExternalStore } from 'react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/utils';
import { useTr } from '@/i18n/use-tr';
import { IconButton } from './icon-button';
import { dismissToast, snapshot, subscribe, type ToastMessage } from './toast-store';

/** Ported from RTS (`apps/web/src/shared/ui/toast.tsx`); the state lives in `toast-store.ts`. */
/* One card surface for every toast; the tone is carried by the icon alone. */
const ICONS = {
  success: { Icon: CheckmarkOutline, cls: 'text-success' },
  error: { Icon: ErrorOutline, cls: 'text-danger' },
  info: { Icon: Information, cls: 'text-info' },
  warning: { Icon: Warning, cls: 'text-warning' },
} as const;

function ToastItem({ toast, closeLabel }: { toast: ToastMessage; closeLabel: string }) {
  const { Icon, cls } = ICONS[toast.tone];
  // Callers pass Vietnamese, like every primitive; server messages pass through unchanged.
  const tr = useTr();
  return (
    <div
      role={toast.tone === 'error' ? 'alert' : 'status'}
      className="pointer-events-auto flex items-start gap-3 rounded-well border bg-card px-3.5 py-3 text-foreground shadow-overlay"
    >
      <Icon className={cn('mt-0.5 size-5 shrink-0', cls)} aria-hidden />
      <div className="min-w-0 flex-1 text-label">
        {toast.title && <div className="mb-0.5 font-semibold">{tr(toast.title)}</div>}
        <p className="m-0 break-words">{tr(toast.message)}</p>
      </div>
      <IconButton size="sm" label={closeLabel} tooltip={false} onClick={() => dismissToast(toast.id)} className="-mt-1 -mr-1">
        <Close aria-hidden />
      </IconButton>
    </div>
  );
}

/**
 * Top right corner of the screen, as in RTS: a toast confirms an action taken in the page the reader is
 * looking at, and the bottom of the `h-dvh` shell can be far from the control they pressed.
 * Toasts are raised through `notify` (lib/notify.ts), never by calling `showToast` in a feature.
 */
export function Toaster() {
  const { t } = useTranslation();
  const list = useSyncExternalStore(subscribe, snapshot, snapshot);
  return (
    // No aria-live here: each toast is its own live region (`alert` / `status`), so it is announced once.
    <div className="pointer-events-none fixed top-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2 pl-4">
      {list.map((toast) => <ToastItem key={toast.id} toast={toast} closeLabel={t('Đóng thông báo')} />)}
    </div>
  );
}
