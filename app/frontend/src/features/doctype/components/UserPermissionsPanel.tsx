import { useQuery } from '@tanstack/react-query';
import { doctypeApi } from '@/api/doctype.api';
import { Alert, SkeletonLines } from '@/shared/ui';
import { getDisplayDoctypeLabel } from '@/features/doctype/lib/labels-vi';

interface UserPermissionRow {
  name: string;
  allow: string;
  for_value: string;
  applicable_for?: string;
  is_default?: number;
}

/**
 * P2-7: danh sách User Permission (phạm vi địa bàn) của một tài khoản, chỉ xem.
 * Không tải được (thiếu quyền đọc / DocType chưa sẵn sàng) thì rơi về liên kết sang Desk.
 */
export function UserPermissionsPanel({ userId }: { userId: string }) {
  const q = useQuery({
    queryKey: ['user-permissions', userId],
    queryFn: () =>
      doctypeApi.list('User Permission', {
        fields: ['name', 'allow', 'for_value', 'applicable_for', 'is_default'],
        filters: [['user', '=', userId]],
        pageLength: 100,
        orderBy: 'allow asc, for_value asc',
      }) as unknown as Promise<UserPermissionRow[]>,
    retry: false,
  });
  const deskUrl = `/app/user-permission?user=${encodeURIComponent(userId)}`;

  return (
    <div className="flex flex-col gap-3 border-t pt-4" data-testid="user-permissions-panel">
      <h3 className="m-0 text-subheading text-foreground">Phạm vi dữ liệu (User Permission)</h3>
      {q.isLoading ? (
        <SkeletonLines lines={2} />
      ) : q.isError ? (
        <Alert tone="warning" title="Không tải được danh sách User Permission">
          Mở trong{' '}
          <a className="underline" href={deskUrl} target="_blank" rel="noreferrer">
            Frappe Desk
          </a>{' '}
          để xem.
        </Alert>
      ) : (q.data ?? []).length === 0 ? (
        <p className="m-0 text-caption text-muted-foreground">
          Tài khoản chưa bị giới hạn theo User Permission nào (thấy mọi địa bàn mà vai trò cho phép).
        </p>
      ) : (
        <table className="w-full text-left text-label">
          <thead>
            <tr className="text-caption text-muted-foreground">
              <th className="py-1 pr-3 font-medium">Loại</th>
              <th className="py-1 pr-3 font-medium">Giá trị</th>
              <th className="py-1 font-medium">Áp dụng cho</th>
            </tr>
          </thead>
          <tbody>
            {(q.data ?? []).map((r) => (
              <tr key={r.name} className="border-t">
                <td className="py-1 pr-3">{getDisplayDoctypeLabel(r.allow)}</td>
                <td className="py-1 pr-3 font-mono">{r.for_value}</td>
                <td className="py-1">{r.applicable_for ? getDisplayDoctypeLabel(r.applicable_for) : 'Mọi loại hồ sơ'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
