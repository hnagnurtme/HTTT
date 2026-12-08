import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { FOCUS_RING } from './control';
import { useTr } from '@/i18n/use-tr';

const TONES = {
  default: 'text-foreground-secondary hover:bg-sunken hover:text-foreground',
  danger: 'text-foreground-secondary hover:bg-sunken hover:text-danger',
} as const;

export interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label'> {
  /** Required: becomes the accessible name and the tooltip. */
  label: string;
  /** Custom tooltip content, or false when another overlay owns the trigger. */
  tooltip?: ReactNode;
  /** Mockup `.ibtn.bd`: a bordered surface button, for toolbars and table rows. */
  isBordered?: boolean;
  tone?: keyof typeof TONES;
  size?: 'sm' | 'md';
}

/** Mockup `.ibtn`: a square icon button, as tall as the controls beside it. Always labelled, with a tooltip. */
export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  { label, tooltip, isBordered = false, tone = 'default', size = 'md', className, children, type = 'button', disabled, ...props },
  ref,
) {
  const tr = useTr();
  const button = (
    <button
      ref={ref}
      type={type}
      aria-label={tr(label)}
      disabled={disabled}
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-control border border-transparent transition-colors',
        'disabled:pointer-events-none disabled:opacity-55 [&_svg]:pointer-events-none [&_svg:not([class*=size-])]:size-4',
        // md matches every 36 px control (Button md, fields, toolbar triggers); sm matches Button sm.
        size === 'md' ? 'size-control' : 'size-control-sm rounded-inner',
        isBordered && 'border-border-strong bg-card',
        TONES[tone],
        FOCUS_RING,
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
  if (tooltip === false) return button;
  return (
    <Tooltip>
      {/* A disabled button gets no pointer events; the span keeps its tooltip reachable. */}
      <TooltipTrigger asChild>{disabled ? <span className="inline-flex" tabIndex={0}>{button}</span> : button}</TooltipTrigger>
      <TooltipContent>{tr(tooltip ?? label)}</TooltipContent>
    </Tooltip>
  );
});
