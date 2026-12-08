import { Wifi } from '@carbon/icons-react';
import logoColour from '@/assets/brand/viot-logo.png';
import logoReverse from '@/assets/brand/viot-logo-reverse.png';
import markColour from '@/assets/brand/viot-mark.png';
import markReverse from '@/assets/brand/viot-mark-reverse.png';
import { cn } from '@/lib/utils';

/*
 * The VIoT logo, its white ground taken out (src/assets/brand): the colour artwork on light
 * surfaces, the reverse (grey letters turned white, the V and the signal kept) on dark ones.
 * `tone="auto"` follows the theme; the login panel, dark in both themes, asks for `reverse`.
 * `hasTagline` keeps "FOR A BRIGHTER WORLD", which is unreadable below about 48 px of height.
 */
export function BrandLogo({ tone = 'auto', hasTagline = false, className }: { tone?: 'auto' | 'colour' | 'reverse'; hasTagline?: boolean; className?: string }) {
  const [colour, reverse] = hasTagline ? [logoColour, logoReverse] : [markColour, markReverse];
  const image = (src: string, extra?: string) => <img src={src} alt="VIoT" draggable={false} className={cn('block h-8 w-auto shrink-0 select-none', className, extra)} />;
  if (tone === 'colour') return image(colour);
  if (tone === 'reverse') return image(reverse);
  return (
    <>
      {image(colour, 'dark:hidden')}
      {image(reverse, 'hidden dark:block')}
    </>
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
      <Wifi />
    </span>
  );
}
