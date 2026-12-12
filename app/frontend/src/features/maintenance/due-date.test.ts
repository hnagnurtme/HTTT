import { describe, expect, it } from 'vitest';
import { daysUntil, formatDueDate, getDueChip } from './due-date';

const today = new Date(2026, 11, 13, 15, 30); // 13/12/2026 giữa chiều

describe('daysUntil', () => {
  it('đếm theo ngày lịch, bỏ qua giờ', () => {
    expect(daysUntil('2026-12-13', today)).toBe(0);
    expect(daysUntil('2026-12-28', today)).toBe(15);
    expect(daysUntil('2026-12-12', today)).toBe(-1);
    expect(daysUntil('2027-01-01 08:00:00', today)).toBe(19);
  });
  it('null khi không phải ngày', () => {
    expect(daysUntil(undefined, today)).toBeNull();
    expect(daysUntil('', today)).toBeNull();
    expect(daysUntil('abc', today)).toBeNull();
  });
});

describe('getDueChip', () => {
  it('Trễ hạn khi đã qua ngày', () => {
    expect(getDueChip('2026-12-12', { today })).toEqual({ kind: 'overdue', label: 'Trễ hạn', days: -1 });
  });
  it('≤ 15 ngày gồm hôm nay và đúng ngày thứ 15', () => {
    expect(getDueChip('2026-12-13', { today })?.label).toBe('≤ 15 ngày');
    expect(getDueChip('2026-12-28', { today })?.kind).toBe('soon');
  });
  it('không nhãn khi còn > 15 ngày', () => {
    expect(getDueChip('2026-12-29', { today })).toBeNull();
  });
  it('không nhãn khi việc đã xong hoặc thiếu ngày', () => {
    expect(getDueChip('2026-12-01', { today, isDone: true })).toBeNull();
    expect(getDueChip(null, { today })).toBeNull();
  });
});

describe('formatDueDate', () => {
  it('đổi sang DD/MM/YYYY', () => {
    expect(formatDueDate('2027-03-01')).toBe('01/03/2027');
    expect(formatDueDate(null)).toBe('');
  });
});
