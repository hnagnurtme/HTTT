import { cva } from 'class-variance-authority';
import { cn } from '@/lib/utils';
import { FOCUS_RING } from './control';

/** A bordered surface button by default, solid orange for the one primary action (Cloudflare-style). */
export const buttonVariants = cva(
  cn(
    'inline-flex shrink-0 items-center justify-center gap-1.5 rounded-control border font-medium whitespace-nowrap transition-colors',
    'disabled:pointer-events-none disabled:opacity-55 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*=size-])]:size-4',
    FOCUS_RING,
  ),
  {
    variants: {
      variant: {
        default: 'border-border-strong bg-card text-foreground hover:bg-sunken',
        /** Same as default: the Cloudflare name for the bordered second action. */
        secondary: 'border-border-strong bg-card text-foreground hover:bg-sunken',
        primary: 'border-primary bg-primary font-semibold text-primary-foreground hover:border-primary-hover hover:bg-primary-hover',
        /** The login button: the logo's sun gradient (mockup `.login .btn.pri`). */
        brand: 'border-transparent bg-brand bg-brand-gradient font-semibold text-white shadow-floating hover:bg-brand-gradient-hover', // ui-conventions-allow: the one sanctioned gradient, login only
        danger: 'border-danger-solid bg-card text-danger hover:bg-sunken',
        'danger-fill': 'border-danger-solid bg-danger-solid font-semibold text-danger-foreground hover:border-danger-solid-hover hover:bg-danger-solid-hover',
        ghost: 'border-transparent bg-transparent font-medium text-foreground hover:bg-sunken',
        link: 'h-auto border-transparent bg-transparent px-0 font-medium text-primary-ink underline-offset-4 hover:underline',
      },
      size: {
        sm: 'h-control-sm rounded-inner px-2.5 text-caption',
        md: 'h-control px-3.5 text-label',
        lg: 'h-control-lg px-4 text-body',
      },
    },
    defaultVariants: { variant: 'default', size: 'md' },
  },
);
