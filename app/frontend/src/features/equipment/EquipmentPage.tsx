import { useState } from 'react';
import { Printer } from '@carbon/icons-react';
import { toPrimitiveString } from '@/features/doctype/lib/schema-helpers';
import { ExtendedListPage } from '@/features/shared/ExtendedListPage';
import { QrLabelDialog, type QrLabelAsset } from './QrLabelDialog';

export function EquipmentPage() {
  const [labelAsset, setLabelAsset] = useState<QrLabelAsset | null>(null);
  return (
    <>
      <ExtendedListPage
        doctype="Asset"
        title="Thiết bị, dụng cụ & Tem QR"
        pinnedFields={['asset_name', 'asset_category', 'location', 'paams_serial_no', 'paams_nguoi_giu']}
        baseFilters={[['paams_loai', '=', 'Thiet_bi']]}
        createDefaults={{ paams_loai: 'Thiet_bi', is_existing_asset: 1, calculate_depreciation: 0 }}
        extraFields={['asset_name', 'location', 'paams_serial_no']}
        extraRowActions={(row) => [
          {
            label: 'In tem QR',
            icon: Printer,
            onClick: () =>
              setLabelAsset({
                name: row.name,
                title: toPrimitiveString(row.asset_name) || row.name,
                serial: toPrimitiveString(row.paams_serial_no) || undefined,
                location: toPrimitiveString(row.location) || undefined,
              }),
          },
        ]}
      />
      <QrLabelDialog asset={labelAsset} onClose={() => setLabelAsset(null)} />
    </>
  );
}

export default EquipmentPage;
