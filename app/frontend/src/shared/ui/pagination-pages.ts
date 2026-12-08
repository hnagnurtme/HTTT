const WINDOW = 1;

/** Page list with gaps: the ends, and one page either side of the current one. */
export function pageNumbers(current: number, total: number): (number | 'gap')[] {
  const out: (number | 'gap')[] = [];
  for (let p = 1; p <= total; p += 1) {
    if (p === 1 || p === total || Math.abs(p - current) <= WINDOW) out.push(p);
    else if (out.at(-1) !== 'gap') out.push('gap');
  }
  return out;
}
