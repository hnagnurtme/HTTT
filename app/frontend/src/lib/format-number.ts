// No thousands grouping: in vi-VN 1033 would print as "1.033", which reads as a decimal next to
// sensor values. Decimals use the Vietnamese comma (0,36).
const integer = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0, useGrouping: false });
const significant = new Intl.NumberFormat('vi-VN', { maximumSignificantDigits: 4, useGrouping: false });

/**
 * Readable form of a sensor value: float32 noise like 0.3596000075340271 becomes 0,3596, small
 * values keep their significant digits (0,00035) and large counters keep their integer part
 * (167799). Callers keep the raw value for tooltips and export.
 */
export function formatNumber(value: number): string {
  if (!Number.isFinite(value)) return String(value);
  return Math.abs(value) >= 1000 ? integer.format(value) : significant.format(value);
}
