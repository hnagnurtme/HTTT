/** Ngưỡng cảnh báo "sắp đến hạn" (ngày), khớp với lịch bảo trì ≤ 15 ngày của quy trình rà soát. */
export const DUE_SOON_DAYS = 15;

export type DueChipKind = 'overdue' | 'soon';
export interface DueChip {
  kind: DueChipKind;
  label: string;
  /** Số ngày còn lại; âm nghĩa là đã trễ. */
  days: number;
}

const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})/;

/** Số ngày từ `today` đến `dueDate` (YYYY-MM-DD, tính theo lịch địa phương); null nếu không đọc được. */
export function daysUntil(dueDate: unknown, today: Date = new Date()): number | null {
  if (typeof dueDate !== 'string') return null;
  const m = ISO_DAY.exec(dueDate.trim());
  if (!m) return null;
  const due = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((due - now) / 86_400_000);
}

/**
 * Nhãn hạn: "Trễ hạn" khi quá ngày đến hạn, "≤ 15 ngày" khi còn 0..15 ngày, ngược lại không nhãn.
 * `isDone` (việc đã xong/hủy) tắt nhãn để không báo động nhầm.
 */
export function getDueChip(dueDate: unknown, opts?: { today?: Date; isDone?: boolean; soonDays?: number }): DueChip | null {
  if (opts?.isDone) return null;
  const days = daysUntil(dueDate, opts?.today);
  if (days === null) return null;
  if (days < 0) return { kind: 'overdue', label: 'Trễ hạn', days };
  if (days <= (opts?.soonDays ?? DUE_SOON_DAYS)) return { kind: 'soon', label: `≤ ${opts?.soonDays ?? DUE_SOON_DAYS} ngày`, days };
  return null;
}

/** YYYY-MM-DD -> DD/MM/YYYY cho hiển thị; giá trị lạ giữ nguyên. */
export function formatDueDate(dueDate: unknown): string {
  if (typeof dueDate !== 'string') return '';
  const m = ISO_DAY.exec(dueDate.trim());
  return m ? `${m[3]}/${m[2]}/${m[1]}` : dueDate;
}
