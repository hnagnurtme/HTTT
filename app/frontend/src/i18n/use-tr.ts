import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

/**
 * For shared primitives: translates a prop when it is a plain string (titles, labels, headers), and
 * passes elements through. Callers keep writing Vietnamese; adding the string to the caller's `locales/en/<namespace>.json` is enough.
 * A plain arrow, not overloads: the React Compiler drops overload-declared inner functions.
 */
export function useTr() {
  const { t } = useTranslation();
  // Keys are runtime strings here, so the typed-key overloads of `t` do not apply.
  const translate = t as unknown as (key: string) => string;
  return <N extends ReactNode>(node: N): N => (typeof node === 'string' && node ? (translate(node) as N) : node);
}
