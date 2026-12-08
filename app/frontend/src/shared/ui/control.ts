/**
 * Shared class atoms for interactive controls (RTS rule E5: one focus ring). Mockup fields and
 * buttons focus with an accent border plus a 3 px accent ring, never the browser outline.
 */
export const FOCUS_RING = 'outline-none focus-visible:border-primary focus-visible:ring-3 focus-visible:ring-ring';

/** Focus ring for a wrapper around an input (`.inp:focus-within`). */
export const FOCUS_WITHIN_RING = 'focus-within:border-primary focus-within:ring-3 focus-within:ring-ring';

/**
 * The trigger of every toolbar dropdown (filters, device and time pickers): one height, radius,
 * border and chevron, so a toolbar reads as one row of the same control. Add
 * FILTER_TRIGGER_ACTIVE while a value is set.
 */
export const FILTER_TRIGGER =
  'inline-flex h-control max-w-72 min-w-0 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-control border border-input bg-card pr-2 pl-3 text-label font-normal text-foreground outline-none transition-colors hover:bg-sunken focus-visible:border-primary focus-visible:ring-3 focus-visible:ring-ring [&>svg]:size-4 [&>svg]:shrink-0 [&>svg]:text-muted-foreground';
export const FILTER_TRIGGER_ACTIVE = 'border-foreground font-medium [&>svg]:text-foreground';

/** What a table cell or value shows when there is nothing to show. */
export const EMPTY_CELL = '—';

/** Accent text link. */
export const TEXT_LINK = 'font-medium text-primary-ink underline-offset-4 hover:underline';
