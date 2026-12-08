import type { ReactNode } from 'react';
import { Close as CloseIcon } from '@carbon/icons-react';
import { Dialog as DialogPrimitive } from 'radix-ui';
import { cn } from '@/lib/utils';
import { IconButton } from './icon-button';

const SIZES = { sm: 'max-w-dialog-sm', md: 'max-w-dialog-md', wide: 'max-w-dialog-lg', xl: 'max-w-dialog-xl' } as const;

/**
 * Mockup `.modal` on Radix Dialog (focus trap, Escape, scroll lock): a 14 px surface over the overlay,
 * header with title and close, a scrolling body, a footer for the actions (primary last).
 */
export function Modal({
  open,
  onOpenChange,
  title,
  description,
  size = 'md',
  footer,
  children,
  className,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: ReactNode;
  description?: ReactNode;
  size?: keyof typeof SIZES;
  footer?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-overlay data-[state=open]:animate-in data-[state=open]:fade-in-0" />
        <DialogPrimitive.Content
          className={cn(
            'fixed top-1/2 left-1/2 z-50 flex max-h-[calc(100dvh-3rem)] w-[calc(100%-2rem)] -translate-1/2 flex-col rounded-overlay bg-card text-card-foreground shadow-overlay outline-none',
            'data-[state=open]:animate-in data-[state=open]:fade-in-0 data-[state=open]:slide-in-from-bottom-2',
            SIZES[size],
            className,
          )}
        >
          <div className="flex items-start justify-between gap-3 border-b px-5 py-4">
            <div className="min-w-0">
              <DialogPrimitive.Title className="m-0 text-heading">{title}</DialogPrimitive.Title>
              {description
                ? <DialogPrimitive.Description className="m-0 mt-1 text-label text-foreground-secondary">{description}</DialogPrimitive.Description>
                : <DialogPrimitive.Description className="sr-only">{title}</DialogPrimitive.Description>}
            </div>
            <DialogPrimitive.Close asChild>
              <IconButton label="Đóng" className="-mt-1 -mr-2"><CloseIcon /></IconButton>
            </DialogPrimitive.Close>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto p-5">{children}</div>
          {footer && <div className="flex flex-wrap justify-end gap-2 border-t px-5 py-3.5">{footer}</div>}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
