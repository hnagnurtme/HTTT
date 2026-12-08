/**
 * The stored tag colour, or the neutral dot when it is empty or not a CSS colour (older rows may
 * hold Ant Design preset names such as "volcano").
 */
export function tagColor(color: string | null | undefined): string {
  if (!color) return 'var(--faint)';
  if (typeof CSS !== 'undefined' && typeof CSS.supports === 'function' && !CSS.supports('color', color)) return 'var(--faint)';
  return color;
}
