import { useId } from 'react';
import { Location } from '@carbon/icons-react';
import { cn } from '@/lib/utils';

/*
 * The PAAMS mark: a map pin holding a 2x2 grid of land parcels (one lit in the logo's sun
 * yellow) on a rounded tile in the brand gradient. Drawn inline so it stays sharp at any size
 * and needs no light/dark variant: the tile carries its own colour. public/favicon.svg is the
 * same drawing; regenerate the PNG favicons from it when the mark changes.
 */
function PaamsMark({ className }: { className?: string }) {
  const id = useId();
  return (
    <svg viewBox="0 0 64 64" role="img" aria-label="PAAMS" className={cn('block aspect-square h-8 w-auto shrink-0 select-none', className)}>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" style={{ stopColor: 'var(--logo-from)' }} />
          <stop offset="1" style={{ stopColor: 'var(--logo-to)' }} />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="14" fill={`url(#${id})`} />
      <path d="M32 53C32 53 17 39 17 27a15 15 0 0 1 30 0c0 12-15 26-15 26Z" className="fill-white" />
      <rect x="25" y="20" width="6" height="6" rx="1" className="fill-logo-parcel" />
      <rect x="33" y="20" width="6" height="6" rx="1" className="fill-logo-parcel-lit" />
      <rect x="25" y="28" width="6" height="6" rx="1" className="fill-logo-parcel" />
      <rect x="33" y="28" width="6" height="6" rx="1" className="fill-logo-parcel" />
    </svg>
  );
}

/*
 * The PAAMS logo. Without `hasTagline` it is the mark alone (the sidebar sets the product name
 * beside it); with it, the mark plus the "PAAMS" wordmark and its tagline, set in the app font.
 * `tone` colours the wordmark: `auto` follows the theme, `reverse` is white for dark panels.
 */
export function BrandLogo({ tone = 'auto', hasTagline = false, className }: { tone?: 'auto' | 'colour' | 'reverse'; hasTagline?: boolean; className?: string }) {
  if (!hasTagline) return <PaamsMark className={className} />;
  const ink = { auto: 'text-foreground', colour: 'text-foreground', reverse: 'text-white' }[tone];
  return (
    <span className={cn('inline-flex h-8 shrink-0 items-center gap-2.5 select-none', ink, className)}>
      <PaamsMark className="h-full" />
      <span className="flex flex-col justify-center leading-none">
        <span className="text-title font-bold tracking-tight">PAAMS</span>
        <span className="mt-1 text-overline font-semibold tracking-wider uppercase opacity-70">Quỹ đất &amp; Tài sản công</span>
      </span>
    </span>
  );
}

const SIZES = { sm: 'size-8 rounded-control [&_svg]:size-4', md: 'size-8.5 rounded-control [&_svg]:size-4.5', lg: 'size-16 rounded-overlay [&_svg]:size-8' } as const;
const TONES = {
  brand: 'bg-brand text-brand-foreground',
  accent: 'bg-primary text-primary-foreground',
  inverse: 'bg-white/15 text-white ring-1 ring-white/30',
} as const;

/** A product glyph on a rounded tile, for places too small for the logo (favicon-sized marks). */
export function BrandMark({ size = 'md', tone = 'brand', className }: { size?: keyof typeof SIZES; tone?: keyof typeof TONES; className?: string }) {
  return (
    <span className={cn('grid shrink-0 place-items-center', SIZES[size], TONES[tone], className)} aria-hidden>
      <Location />
    </span>
  );
}
