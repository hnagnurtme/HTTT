/**
 * Rows-per-page choices for every paged list, and the size a list opens at. One set app-wide so
 * the "Số dòng" select reads the same on every screen.
 */
export const PAGE_SIZES = [10, 15, 20, 50, 100];
export const DEFAULT_PAGE_SIZE = 20;

/** A size from the URL (or anywhere untrusted): kept only when it is one of the choices. */
export function readPageSize(raw: string | null | undefined): number {
  const n = Number(raw);
  return PAGE_SIZES.includes(n) ? n : DEFAULT_PAGE_SIZE;
}
