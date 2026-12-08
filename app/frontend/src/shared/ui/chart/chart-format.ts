import dayjs from 'dayjs';
import { formatNumber } from '@/lib/format-number';

export const withUnit = (value: number, unit?: string | null) => `${formatNumber(value)}${unit ? ` ${unit}` : ''}`;

/** Axis ticks read hours inside two days, dates beyond. */
export function timeTickFormat(times: string[]): string {
  if (times.length < 2) return 'HH:mm';
  return dayjs(times[times.length - 1]).diff(times[0], 'hour') > 48 ? 'DD/MM' : 'HH:mm';
}

export const TOOLTIP_TIME = 'DD/MM/YYYY HH:mm';

/**
 * Daily aggregates are bucketed by the database in this zone (backend DAILY_BUCKET_TIMEZONE), so a
 * day label must be read in it too: in the browser's zone a UTC user would see the day before.
 */
export const BUCKET_TIMEZONE = 'Asia/Ho_Chi_Minh';

const DAY_PARTS = new Intl.DateTimeFormat('en-GB', { timeZone: BUCKET_TIMEZONE, day: '2-digit', month: '2-digit', year: 'numeric' });

/** `DD/MM` (or `DD/MM/YYYY`) of the day a daily bucket stands for. */
export function formatBucketDay(instant: string | number, isWithYear = false): string {
  const parts = Object.fromEntries(DAY_PARTS.formatToParts(new Date(instant)).map((p) => [p.type, p.value]));
  return `${parts.day}/${parts.month}${isWithYear ? `/${parts.year}` : ''}`;
}
