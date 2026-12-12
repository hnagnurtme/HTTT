/** Đặt cột `columnId` ngay sau cột định danh (cột đầu) để không phải cuộn ngang mới thấy. */
export function prioritizeColumn<T extends { id: string }>(columns: T[], columnId: string): T[] {
  const idx = columns.findIndex((c) => c.id === columnId);
  if (idx <= 1) return columns;
  const next = [...columns];
  const [col] = next.splice(idx, 1);
  next.splice(1, 0, col);
  return next;
}
