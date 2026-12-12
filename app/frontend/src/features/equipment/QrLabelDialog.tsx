import { Printer } from '@carbon/icons-react';
import { useQuery } from '@tanstack/react-query';
import { extractFrappeError } from '@/api/doctype.api';
import { frappeClient } from '@/api/frappe-client';
import { Alert, Button, Modal } from '@/shared/ui';
import { assetDeepLinkUrl, QR_LABEL_PRINT_CSS, sanitizeQrSvg } from './qr-label';

export interface QrLabelAsset {
  name: string;
  title: string;
  serial?: string;
  location?: string;
}

async function fetchQrSvg(asset: string): Promise<string> {
  const res = await frappeClient.get<{ message?: unknown }>('/api/method/paams.tai_san.qr.get_qr_svg', { params: { asset } });
  const svg = sanitizeQrSvg(res.data?.message);
  if (!svg) throw new Error('Máy chủ trả về mã QR không hợp lệ.');
  return svg;
}

/** Xem trước tem 50x30 mm và in bằng window.print (CSS @page + @media print chỉ in nhãn). */
export function QrLabelDialog({ asset, onClose }: { asset: QrLabelAsset | null; onClose: () => void }) {
  const shown = asset;
  const query = useQuery({
    queryKey: ['asset-qr-svg', asset?.name],
    queryFn: () => fetchQrSvg(asset!.name),
    enabled: Boolean(asset),
    staleTime: 5 * 60_000,
  });

  const link = shown ? assetDeepLinkUrl(window.location.origin, shown.name, 'Thiet_bi') : '';

  return (
    <Modal
      open={Boolean(asset)}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title="In tem QR thiết bị"
      description="Tem 50 × 30 mm. Quét mã sẽ mở thẳng thiết bị này trong PAAMS."
      footer={
        <>
          <Button variant="default" onClick={onClose}>
            Đóng
          </Button>
          <Button variant="primary" disabled={!query.data} onClick={() => window.print()}>
            <Printer size={16} aria-hidden />
            In tem
          </Button>
        </>
      }
    >
      <style>{QR_LABEL_PRINT_CSS}</style>
      {query.isError && (
        <Alert tone="danger" title="Không lấy được mã QR">
          {extractFrappeError(query.error)}
        </Alert>
      )}
      {shown && (
        <div
          id="qr-label-print"
          className="mx-auto flex items-center gap-2 border border-dashed border-border-strong bg-white p-1.5 text-black"
          style={{ width: '50mm', height: '30mm', boxSizing: 'border-box' }}
        >
          <div
            aria-label={`Mã QR của ${shown.name}`}
            className="shrink-0 [&_svg]:h-full [&_svg]:w-full"
            style={{ width: '22mm', height: '22mm' }}
            // SVG do máy chủ PAAMS sinh, đã qua sanitizeQrSvg.
            dangerouslySetInnerHTML={{ __html: query.data ?? '' }}
          />
          <div className="min-w-0 flex-1 overflow-hidden" style={{ fontSize: '2.4mm', lineHeight: 1.2 }}>
            <div className="font-bold" style={{ fontSize: '3mm' }}>
              {shown.title}
            </div>
            <div className="font-mono">{shown.name}</div>
            {shown.serial && <div>SN: {shown.serial}</div>}
            {shown.location && <div>{shown.location}</div>}
          </div>
        </div>
      )}
      {link && <p className="mt-3 break-all text-center font-mono text-caption text-muted-foreground">{link}</p>}
      {query.isPending && asset && <p className="mt-3 text-center text-caption text-muted-foreground">Đang tạo mã QR...</p>}
    </Modal>
  );
}
