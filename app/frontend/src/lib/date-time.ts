import type { Dayjs } from 'dayjs';

/** Put `HH:mm` from a time input onto a day, clearing seconds. */
export const withTime = (day: Dayjs, hhmm: string): Dayjs => {
  const [h, m] = hhmm.split(':').map(Number);
  return day.hour(h || 0).minute(m || 0).second(0).millisecond(0);
};
