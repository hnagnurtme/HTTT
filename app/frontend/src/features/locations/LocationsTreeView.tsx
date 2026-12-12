import { useMemo, useState, type ReactNode } from 'react';
import { ChevronDown, ChevronRight } from '@carbon/icons-react';
import { computeGeoAreaM2, parseFrappeGeolocation } from '@/shared/map';
import { Badge, Button, EmptyState, IconButton } from '@/shared/ui';
import { buildLocationTree, flattenLocationTree, groupNames, locationLevelLabel, type LocationNodeData } from './locations-tree';

/** Cây địa bàn Xã -> Thôn (chỉ đọc; sửa/xóa qua hành động dòng của trang). */
export function LocationsTreeView<T extends LocationNodeData & { location?: unknown }>({
  locations,
  query,
  onEdit,
  renderActions,
}: {
  locations: T[];
  query: string;
  onEdit: (name: string) => void;
  renderActions: (row: T) => ReactNode;
}) {
  const roots = useMemo(() => buildLocationTree(locations), [locations]);
  const [expanded, setExpanded] = useState<ReadonlySet<string>>(() => new Set(groupNames(buildLocationTree(locations))));
  const rows = useMemo(() => flattenLocationTree(roots, expanded, query), [roots, expanded, query]);

  const toggle = (name: string) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      if (!next.delete(name)) next.add(name);
      return next;
    });

  if (rows.length === 0) {
    return <EmptyState isCompact title="Không có địa bàn phù hợp" description="Đổi từ khóa tìm kiếm hoặc thêm địa bàn mới." />;
  }

  return (
    <div>
      <div className="flex items-center justify-end gap-2 border-b px-4 py-2">
        <Button size="sm" variant="ghost" onClick={() => setExpanded(new Set(groupNames(roots)))}>
          Mở tất cả
        </Button>
        <Button size="sm" variant="ghost" onClick={() => setExpanded(new Set())}>
          Thu gọn
        </Button>
      </div>
      <ul role="tree" aria-label="Cây địa bàn" className="m-0 list-none p-0">
        {rows.map((row) => {
          const hasChildren = row.childCount > 0;
          const fc = parseFrappeGeolocation(row.item.location);
          const area = fc ? computeGeoAreaM2(fc) : 0;
          return (
            <li
              key={row.item.name}
              role="treeitem"
              aria-level={row.depth + 1}
              aria-expanded={hasChildren ? row.isExpanded : undefined}
              className="flex items-center gap-3 border-b px-4 py-2 last:border-b-0 hover:bg-muted"
              style={{ paddingLeft: `${1 + row.depth * 1.75}rem` }}
            >
              {hasChildren ? (
                <IconButton
                  label={row.isExpanded ? `Thu gọn ${row.item.location_name}` : `Mở ${row.item.location_name}`}
                  onClick={() => toggle(row.item.name)}
                >
                  {row.isExpanded ? <ChevronDown aria-hidden /> : <ChevronRight aria-hidden />}
                </IconButton>
              ) : (
                <span className="size-6 shrink-0" aria-hidden />
              )}
              <Button variant="link" size="sm" onClick={() => onEdit(row.item.name)}>
                {row.item.location_name}
              </Button>
              <Badge variant="label" tone={hasChildren ? 'info' : 'neutral'}>
                {locationLevelLabel(row)}
              </Badge>
              {hasChildren && <span className="text-caption text-muted-foreground">{row.leafCount} thôn/khu vực</span>}
              <span className="ml-auto flex items-center gap-3">
                <Badge variant="status" tone={fc ? 'ok' : 'neutral'}>
                  {fc ? (area > 0 ? `Đã vẽ · ${area.toLocaleString('vi-VN')} m²` : 'Đã có tọa độ') : 'Chưa vẽ ranh giới'}
                </Badge>
                {renderActions(row.item)}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
