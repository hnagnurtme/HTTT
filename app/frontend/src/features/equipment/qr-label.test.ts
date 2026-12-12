import { describe, expect, it } from 'vitest';
import { assetDeepLinkPath, assetDeepLinkUrl, QR_LABEL_PRINT_CSS, sanitizeQrSvg } from './qr-label';

describe('qr deep link', () => {
  it('thiết bị về /equipment, công trình về /infra, mã được mã hóa', () => {
    expect(assetDeepLinkPath('ACC-ASS-2026-00001', 'Thiet_bi')).toBe('/#/equipment?search=ACC-ASS-2026-00001');
    expect(assetDeepLinkPath('A B', 'Cong_trinh')).toBe('/#/infra?search=A%20B');
  });
  it('URL tuyệt đối bỏ dấu / thừa ở origin', () => {
    expect(assetDeepLinkUrl('http://x.localhost:5174/', 'AST-1', 'Thiet_bi')).toBe('http://x.localhost:5174/#/equipment?search=AST-1');
  });
  it('CSS in đặt khổ tem 50x30 mm', () => {
    expect(QR_LABEL_PRINT_CSS).toContain('size: 50mm 30mm');
  });
});

describe('sanitizeQrSvg', () => {
  it('nhận svg sạch', () => {
    expect(sanitizeQrSvg('<?xml version="1.0"?><svg width="1"></svg>')).toContain('<svg');
  });
  it('từ chối thứ không phải svg hoặc có script', () => {
    expect(sanitizeQrSvg('<div/>')).toBeNull();
    expect(sanitizeQrSvg('<svg><script>x</script></svg>')).toBeNull();
    expect(sanitizeQrSvg('<svg onload="x()"></svg>')).toBeNull();
    expect(sanitizeQrSvg(42)).toBeNull();
  });
});
