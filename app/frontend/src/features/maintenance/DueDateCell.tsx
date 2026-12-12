import { Badge } from '@/shared/ui';
import { formatDueDate, getDueChip } from './due-date';

/** Ngày đến hạn không bị cắt (nowrap) kèm nhãn "Trễ hạn" / "≤ 15 ngày" tính ở client. */
export function DueDateCell({ value, isDone = false, today }: { value: unknown; isDone?: boolean; today?: Date }) {
  const text = formatDueDate(value);
  if (!text) return <span className="text-muted-foreground">—</span>;
  const chip = getDueChip(value, { isDone, today });
  return (
    <div className="flex items-center gap-2 whitespace-nowrap">
      <span className="tabular-nums">{text}</span>
      {chip && (
        <Badge variant="status" tone={chip.kind === 'overdue' ? 'crit' : 'warn'}>
          {chip.label}
        </Badge>
      )}
    </div>
  );
}
