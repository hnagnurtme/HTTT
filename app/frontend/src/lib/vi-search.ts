/** Lower-case, strip diacritics and map đ->d so "toa a" matches "Toà A". */
export const foldVi = (s: string) =>
  s.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();

/**
 * cmdk `filter`: matches the search against the item's keywords only (never its `value`, which is
 * usually an id). Every whitespace-separated term must appear. Returns 1 for a match, 0 otherwise.
 */
export const viCommandFilter = (_value: string, search: string, keywords?: string[]) => {
  const hay = foldVi((keywords ?? []).join(' '));
  const terms = foldVi(search).split(/\s+/).filter(Boolean);
  return terms.every((t) => hay.includes(t)) ? 1 : 0;
};
