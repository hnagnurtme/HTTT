import { useState, type ReactNode } from 'react';
import { Spinner } from '@/shared/ui/spinner';
import {
  AlertDialog, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { useTr } from '@/i18n/use-tr';
import { Button } from '@/shared/ui';

/**
 * Yes/no dialog (replaces antd Popconfirm and modal.confirm). `onConfirm` may return a promise
 * (pass `mutateAsync`, not `mutate`): the confirm button shows a spinner until it settles, and the
 * dialog stays open if it rejects so the mutation's own toast can be read. Clicks inside the dialog
 * don't bubble to whatever opened it (a table row, say).
 */
export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirmLabel = 'Xác nhận',
  cancelLabel = 'Huỷ',
  destructive = false,
  onConfirm,
  children,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: ReactNode;
  description?: ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  destructive?: boolean;
  onConfirm: () => void | Promise<unknown>;
  /** Extra inputs between the text and the buttons (the description is a paragraph, so no controls there). */
  children?: ReactNode;
}) {
  const tr = useTr();
  const [pending, setPending] = useState(false);
  const confirm = async () => {
    setPending(true);
    try {
      await onConfirm();
      onOpenChange(false);
    } catch {
      /* stays open; the caller already reported the failure */
    } finally {
      setPending(false);
    }
  };
  return (
    <AlertDialog open={open} onOpenChange={(o) => { if (!pending) onOpenChange(o); }}>
      <AlertDialogContent className="rounded-overlay" onClick={(e) => e.stopPropagation()}>
        <AlertDialogHeader>
          <AlertDialogTitle>{tr(title)}</AlertDialogTitle>
          {description && <AlertDialogDescription>{tr(description)}</AlertDialogDescription>}
        </AlertDialogHeader>
        {children}
        <AlertDialogFooter>
          <Button disabled={pending} onClick={() => onOpenChange(false)}>{tr(cancelLabel)}</Button>
          <Button variant={destructive ? 'danger-fill' : 'primary'} disabled={pending} onClick={() => void confirm()}>
            {pending && <Spinner />}
            {tr(confirmLabel)}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
