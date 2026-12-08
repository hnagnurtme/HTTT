import { type ClassValue, clsx } from 'clsx';
import { extendTailwindMerge } from 'tailwind-merge';

/*
 * tailwind-merge only knows Tailwind's default scales. Without this, it reads `text-label` (a type
 * role) as a text colour and drops it next to `text-muted-foreground`, and it cannot tell that
 * `rounded-control` and `rounded-surface` conflict. Teach it the role scales from index.css.
 */
const twMerge = extendTailwindMerge({
  extend: {
    // Height and size tokens from index.css (h-field, h-control, size-control...), so a later one
    // replaces an earlier one instead of both landing in the class list.
    theme: { spacing: ['field', 'control', 'control-sm', 'control-lg', 'appbar', 'row', 'row-compact'] },
    classGroups: {
      'font-size': [{ text: ['display', 'metric', 'title', 'heading', 'subheading', 'body', 'label', 'caption', 'overline', '2xs'] }],
      rounded: [{ rounded: ['inner', 'control', 'well', 'surface', 'overlay', 'pill'] }],
      shadow: [{ shadow: ['raised', 'floating', 'overlay'] }],
    },
  },
});

/** Merge Tailwind class lists; later classes win over conflicting earlier ones. */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
