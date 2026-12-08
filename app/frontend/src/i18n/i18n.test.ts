import dayjs from 'dayjs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import i18n, { NAMESPACES } from '@/i18n';

/** Every English catalogue file, by namespace. */
const catalogues = import.meta.glob<Record<string, string>>('./locales/en/*.json', { eager: true, import: 'default' });

const placeholders = (s: string) => [...s.matchAll(/\{\{(\w+)\}\}/g)].map((m) => m[1]).sort();

describe('i18n', () => {
  afterEach(() => void i18n.changeLanguage('vi'));

  it('shows the Vietnamese key itself in Vietnamese and the catalogue in English', async () => {
    expect(i18n.t('Đăng nhập')).toBe('Đăng nhập');
    await i18n.changeLanguage('en');
    expect(i18n.t('Đăng nhập')).toBe('Sign in');
    expect(i18n.t('Trang {{page}}', { page: 3 })).toBe('Page 3');
  });

  it('falls back to Vietnamese for a string not yet translated', async () => {
    await i18n.changeLanguage('en');
    expect(i18n.t('Chuỗi chưa dịch')).toBe('Chuỗi chưa dịch');
  });

  it('tells a role from the menu of the same Vietnamese name', async () => {
    expect(i18n.t('Quản trị', { context: 'role' })).toBe('Quản trị');
    await i18n.changeLanguage('en');
    expect(i18n.t('Quản trị', { context: 'role' })).toBe('Admin');
    expect(i18n.t('Quản trị')).toBe('Administration');
  });

  it('keeps every placeholder on both sides of the catalogue', () => {
    for (const file of Object.values(catalogues)) {
      for (const [key, value] of Object.entries(file)) expect(placeholders(value), key).toEqual(placeholders(key.replace(/_role$/, '')));
    }
  });

  it('has one file per namespace and each key in only one of them', () => {
    expect(Object.keys(catalogues).map((p) => p.replace(/^.*\/(\w+)\.json$/, '$1')).sort()).toEqual([...NAMESPACES].sort());
    const seen = new Map<string, string>();
    for (const [path, file] of Object.entries(catalogues)) {
      for (const key of Object.keys(file)) {
        expect(seen.get(key), `${key} in ${path}`).toBeUndefined();
        seen.set(key, path);
      }
    }
  });

  it('finds a key of another namespace, for primitives translating a caller\'s string', async () => {
    await i18n.changeLanguage('en');
    expect(i18n.t('Hồ sơ thửa đất 5%')).toBe('5% Land Parcels');
    expect(i18n.t('Hồ sơ thửa đất 5%', { ns: 'layout' })).toBe('5% Land Parcels');
  });

  it('keeps Day.js on the interface language when the language changes', async () => {
    await i18n.changeLanguage('en');
    expect(dayjs.locale()).toBe('en');
    await i18n.changeLanguage('vi');
    expect(dayjs.locale()).toBe('vi');
  });

  it('restores a saved English choice on reload, for i18n, Day.js and the html lang', async () => {
    localStorage.setItem('app.lang', 'en');
    vi.resetModules();
    const { default: fresh, i18nReady } = await import('@/i18n');
    await i18nReady;
    expect(fresh.language).toBe('en');
    expect(fresh.t('Đăng nhập')).toBe('Sign in');
    expect(dayjs.locale()).toBe('en');
    expect(document.documentElement.lang).toBe('en');
    localStorage.removeItem('app.lang');
    await fresh.changeLanguage('vi');
  });
});
