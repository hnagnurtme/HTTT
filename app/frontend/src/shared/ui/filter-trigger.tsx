import { forwardRef, type ButtonHTMLAttributes } from 'react';
import { cn } from '@/lib/utils';
import { FILTER_TRIGGER, FILTER_TRIGGER_ACTIVE } from './control';

/**
 * The button that opens a toolbar dropdown (filters, device and time pickers): 36 px, the field
 * border and radius, a chevron child; the accent tint while `isActive` (a value is set).
 */
export const FilterTrigger = forwardRef<HTMLButtonElement, ButtonHTMLAttributes<HTMLButtonElement> & { isActive?: boolean }>(
  function FilterTrigger({ isActive = false, className, type = 'button', ...props }, ref) {
    return <button ref={ref} type={type} className={cn(FILTER_TRIGGER, isActive && FILTER_TRIGGER_ACTIVE, className)} {...props} />;
  },
);
