import { cn } from '@/lib/utils';

/**
 * Busy indicator. Carbon ships no spinner glyph (its loader lives in @carbon/react), so this draws
 * the same open ring Carbon uses: a faint track with a quarter arc that turns.
 */
export function Spinner({ className, ...props }: { className?: string; 'aria-hidden'?: boolean | 'true' | 'false' }) {
  return (
    <svg viewBox="0 0 16 16" width={16} height={16} fill="none" aria-hidden className={cn('animate-spin', className)} {...props}>
      <circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeOpacity={0.25} strokeWidth={1.5} />
      <path d="M8 1.5a6.5 6.5 0 0 1 6.5 6.5" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" />
    </svg>
  );
}
