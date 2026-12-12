/** Giá trị Select `level` của PAAMS Review Task (khớp DocType), dùng khi chưa tải xong metadata. */
export const ALL_LEVELS = ['Thong_Bao', 'Canh_Bao', 'Khan_Cap', 'Qua_Han', 'Sap_Den_Han', 'Tre_Han'] as const;

/** Mức làm việc phải xử lý ngay (quá/trễ hạn, khẩn cấp). */
export function isUrgentLevel(level: unknown): boolean {
  return level === 'Khan_Cap' || level === 'Qua_Han' || level === 'Tre_Han';
}
