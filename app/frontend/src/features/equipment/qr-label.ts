/** Đường dẫn hash của giao diện React mở tài sản; khớp `asset_ui_path` ở paams/tai_san/qr.py. */
export function assetDeepLinkPath(asset: string, loai?: string | null): string {
  const route = loai === 'Cong_trinh' ? 'infra' : 'equipment';
  return `/#/${route}?search=${encodeURIComponent(asset)}`;
}

/** Link tuyệt đối để hiển thị trên tem (chữ nhỏ dưới mã QR). */
export function assetDeepLinkUrl(origin: string, asset: string, loai?: string | null): string {
  return origin.replace(/\/+$/, '') + assetDeepLinkPath(asset, loai);
}

/** CSS in tem 50x30 mm: chỉ nhãn được in, mọi thứ khác bị ẩn. */
export const QR_LABEL_PRINT_CSS = `
@page { size: 50mm 30mm; margin: 0; }
@media print {
  body * { visibility: hidden !important; }
  #qr-label-print, #qr-label-print * { visibility: visible !important; }
  #qr-label-print { position: fixed; left: 0; top: 0; width: 50mm; height: 30mm; margin: 0; border: 0; border-radius: 0; background: #fff; color: #000; }
}`;

/** Chặn SVG lạ: chỉ nhận chuỗi bắt đầu bằng <svg hoặc <?xml, loại bỏ script/on* trước khi chèn vào DOM. */
export function sanitizeQrSvg(raw: unknown): string | null {
  if (typeof raw !== 'string') return null;
  const s = raw.trim();
  if (!/^(<\?xml[^>]*\?>\s*)?<svg[\s>]/i.test(s)) return null;
  if (/<script|\son\w+\s*=|javascript:/i.test(s)) return null;
  return s;
}
