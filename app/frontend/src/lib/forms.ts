import type { KeyboardEvent } from 'react';

/** Enter inside a single-line input must not submit a form whose save replaces a whole record. */
export const blockEnterSubmit = (e: KeyboardEvent<HTMLFormElement>) => {
  if (e.key === 'Enter' && e.target instanceof HTMLInputElement) e.preventDefault();
};
