import type { ComponentType } from 'react';

/**
 * Any icon a prop can take: a Carbon icon from `@carbon/icons-react`, or `Spinner` while busy.
 * Sizing and colour come from the caller's classes (`size-*`, `text-*`); Carbon icons fill with
 * `currentColor`.
 */
export type IconType = ComponentType<{ className?: string }>;
