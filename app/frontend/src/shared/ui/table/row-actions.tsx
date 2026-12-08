import { useState, type ReactNode } from 'react';
import type { IconType } from '../icon';
import { ConfirmDialog } from '@/components/confirm-dialog';
import { IconButton } from '../icon-button';

export interface RowAction {
  label: string;
  icon: IconType;
  onClick: () => void | Promise<unknown>;
  tone?: 'default' | 'danger';
  /** A danger action asks first; pass what the dialog says. */
  confirm?: { title: ReactNode; description?: ReactNode; confirmLabel?: string };
  disabled?: boolean;
  /** Tooltip when it differs from the label (why it is disabled). */
  tooltip?: ReactNode;
}

function Action({ action }: { action: RowAction }) {
  const [open, setOpen] = useState(false);
  const { icon: Icon, label, onClick, tone = 'default', confirm, disabled, tooltip } = action;
  const run = () => void Promise.resolve(onClick()).catch(() => undefined);
  return (
    <>
      <IconButton label={label} tooltip={tooltip} tone={tone} isBordered disabled={disabled} onClick={() => (confirm ? setOpen(true) : run())}>
        <Icon />
      </IconButton>
      {confirm && (
        <ConfirmDialog
          open={open}
          onOpenChange={setOpen}
          title={confirm.title}
          description={confirm.description}
          confirmLabel={confirm.confirmLabel ?? label}
          destructive={tone === 'danger'}
          onConfirm={onClick}
        />
      )}
    </>
  );
}

/** Mockup `.acts`: the row's icon buttons, end-aligned, 6 px apart. */
export function RowActions({ actions }: { actions: RowAction[] }) {
  return (
    <div className="flex items-center justify-end gap-1.5 whitespace-nowrap">
      {actions.map((a) => <Action key={a.label} action={a} />)}
    </div>
  );
}
