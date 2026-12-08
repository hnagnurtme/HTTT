import { createContext, forwardRef, useContext, useId, type InputHTMLAttributes, type ReactNode, type TextareaHTMLAttributes } from 'react';
import { cn } from '@/lib/utils';
import { Select as RadixSelect, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { FOCUS_RING, FOCUS_WITHIN_RING } from './control';
import { useTr } from '@/i18n/use-tr';

interface FieldIds { id: string; describedBy?: string; isInvalid: boolean }
const FieldContext = createContext<FieldIds | null>(null);

/** The control inside a Field picks up its id, error link and invalid state from here. */
function useFieldIds(id?: string): Partial<FieldIds> {
  const field = useContext(FieldContext);
  return { id: id ?? field?.id, describedBy: field?.describedBy, isInvalid: field?.isInvalid };
}

/**
 * Mockup `.field`: 13/600 label over the control, a hint or an error under it. The control gets the
 * label's id and `aria-describedby` to the error, so screen readers read both.
 */
export function Field({
  label,
  hint,
  error,
  aside,
  children,
  className,
}: {
  label: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  /** Right side of the label row (a "Quên mật khẩu?" link, a counter). */
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  const tr = useTr();
  const id = useId();
  const messageId = `${id}-message`;
  const message = error ?? hint;
  return (
    <FieldContext.Provider value={{ id, describedBy: message ? messageId : undefined, isInvalid: Boolean(error) }}>
      <div className={cn('flex flex-col gap-1.5', className)}>
        <div className="flex items-center justify-between gap-2">
          <label htmlFor={id} className="text-label font-semibold text-foreground">{tr(label)}</label>
          {aside}
        </div>
        {children}
        {message && (
          <p id={messageId} className={cn('m-0 text-caption', error ? 'text-danger' : 'text-muted-foreground')}>
            {tr(message)}
          </p>
        )}
      </div>
    </FieldContext.Provider>
  );
}

const FIELD_BOX = 'h-field w-full min-w-0 rounded-control border border-input bg-card text-body text-foreground transition-[border-color,box-shadow]';

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  /** Leading icon inside the box (mockup `.inp` with an icon). */
  icon?: ReactNode;
  /** Trailing slot inside the box (a show-password IconButton, a unit). */
  trailing?: ReactNode;
}

/** Mockup `.inp`: 40 px, strong border, accent focus ring; red border when its Field has an error. */
export const Input = forwardRef<HTMLInputElement, InputProps>(function Input({ icon, trailing, className, id, ...props }, ref) {
  const ids = useFieldIds(id);
  const a11y = { id: ids.id, 'aria-describedby': ids.describedBy, 'aria-invalid': ids.isInvalid || undefined };
  if (!icon && !trailing) {
    return (
      <input
        ref={ref}
        {...a11y}
        className={cn(FIELD_BOX, 'px-3 placeholder:text-muted-foreground disabled:bg-muted disabled:text-foreground-secondary aria-invalid:border-danger-solid', FOCUS_RING, className)}
        {...props}
      />
    );
  }
  return (
    <div
      className={cn(
        FIELD_BOX,
        'flex items-center gap-2 px-3 text-muted-foreground has-disabled:bg-muted has-aria-invalid:border-danger-solid [&>svg]:size-4 [&>svg]:shrink-0',
        FOCUS_WITHIN_RING,
        className,
      )}
    >
      {icon}
      <input
        ref={ref}
        {...a11y}
        className="h-full min-w-0 flex-1 border-0 bg-transparent text-foreground outline-none placeholder:text-muted-foreground disabled:text-foreground-secondary"
        {...props}
      />
      {trailing}
    </div>
  );
});

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function Textarea({ className, id, ...props }, ref) {
  const ids = useFieldIds(id);
  return (
    <textarea
      ref={ref}
      id={ids.id}
      aria-describedby={ids.describedBy}
      aria-invalid={ids.isInvalid || undefined}
      className={cn(
        'min-h-20 w-full rounded-control border border-input bg-card px-3 py-2 text-body placeholder:text-muted-foreground disabled:bg-muted aria-invalid:border-danger-solid',
        FOCUS_RING,
        className,
      )}
      {...props}
    />
  );
});

export interface SelectOption<T extends string> { value: T; label: ReactNode }

/** Mockup `.sel` on Radix Select: 40 px (`md`) or 36 px (`sm`, toolbars), options as data. */
export function Select<T extends string>({
  value,
  onValueChange,
  options,
  placeholder,
  size = 'md',
  label,
  disabled,
  className,
  id,
}: {
  value: T | undefined;
  onValueChange: (value: T) => void;
  options: SelectOption<T>[];
  placeholder?: string;
  size?: 'sm' | 'md';
  /** Accessible name when no Field labels it. */
  label?: string;
  disabled?: boolean;
  className?: string;
  id?: string;
}) {
  const tr = useTr();
  const ids = useFieldIds(id);
  return (
    <RadixSelect value={value} onValueChange={(v) => onValueChange(v as T)} disabled={disabled}>
      <SelectTrigger
        id={ids.id}
        aria-label={label && tr(label)}
        aria-describedby={ids.describedBy}
        aria-invalid={ids.isInvalid || undefined}
        size={size === 'sm' ? 'sm' : 'default'}
        className={cn('w-full', className)}
      >
        <SelectValue placeholder={placeholder && tr(placeholder)} />
      </SelectTrigger>
      <SelectContent>
        {options.map((o) => <SelectItem key={o.value} value={o.value}>{tr(o.label)}</SelectItem>)}
      </SelectContent>
    </RadixSelect>
  );
}
