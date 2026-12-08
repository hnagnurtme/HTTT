import { describe, expect, it } from 'vitest';
import { foldVi, viCommandFilter } from './vi-search';

describe('foldVi', () => {
  it('drops diacritics and đ', () => {
    expect(foldVi('Toà A / Tầng 3 / Phòng Điều Khiển')).toBe('toa a / tang 3 / phong dieu khien');
  });
});

describe('viCommandFilter', () => {
  it('matches every term against keywords, never the value', () => {
    expect(viCommandFilter('uuid-3', 'toa a', ['Toà A', 'Toà A / Tầng 3'])).toBe(1);
    expect(viCommandFilter('uuid-3', 'tang 3', ['Toà A / Tầng 3'])).toBe(1);
    expect(viCommandFilter('uuid-3', '3', ['Toà B'])).toBe(0);
    expect(viCommandFilter('uuid-3', '', ['x'])).toBe(1);
  });
});
