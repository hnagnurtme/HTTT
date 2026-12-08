/**
 * Whether the desktop sidebar is folded to its 68 px rail, remembered per user in this browser.
 * Storage may be unavailable (private mode, blocked site data), which just means expanded.
 */
const keyFor = (userId: string | undefined) => `devmgmt_sidebar_collapsed:${userId ?? 'anon'}`;

export function readSidebarCollapsed(userId: string | undefined): boolean {
  try { return localStorage.getItem(keyFor(userId)) === '1'; } catch { return false; }
}

export function writeSidebarCollapsed(userId: string | undefined, collapsed: boolean): void {
  try { localStorage.setItem(keyFor(userId), collapsed ? '1' : '0'); } catch { /* not remembered, still works */ }
}
