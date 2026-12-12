import { useState } from 'react';
import { extractFrappeError } from '@/api/doctype.api';
import { useApplyWorkflowAction, useWorkflowActions } from '@/features/doctype/hooks/useDocType';
import { notify } from '@/lib/notify';
import { Badge, Button } from '@/shared/ui';

/** Hành động nguy hiểm/trả về: hiện dạng phụ để không lẫn với nút tiến trình chính. */
const SECONDARY_ACTIONS = new Set(['Trả lại sửa', 'Từ chối Thanh lý', 'Yêu cầu chỉnh sửa']);

export function WorkflowActions({
  doctype,
  name,
  dirty,
  onError,
  onApplied,
}: {
  doctype: string;
  name: string;
  /** Form có thay đổi chưa lưu: chặn bấm để tránh mất dữ liệu. */
  dirty: boolean;
  onError: (message: string | null) => void;
  onApplied: () => void;
}) {
  const { data } = useWorkflowActions(doctype, name, true);
  const apply = useApplyWorkflowAction(doctype);
  const [pending, setPending] = useState<string | null>(null);

  if (!data?.has_workflow) return null;

  const run = async (action: string) => {
    onError(null);
    setPending(action);
    try {
      const res = await apply.mutateAsync({ name, action });
      notify.success(`${action}: ${name} → ${res.state ?? ''}`);
      onApplied();
    } catch (err) {
      onError(extractFrappeError(err));
    } finally {
      setPending(null);
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-2" data-testid="workflow-actions">
      {data.state && <Badge tone="info">{data.state}</Badge>}
      {data.actions.length === 0 && (
        <span className="text-caption text-muted-foreground">Không có hành động nào dành cho vai trò của bạn ở bước này.</span>
      )}
      {data.actions.map((a) => (
        <Button
          key={a.action}
          variant={SECONDARY_ACTIONS.has(a.action) ? 'secondary' : 'primary'}
          disabled={dirty || apply.isPending}
          isLoading={pending === a.action}
          title={dirty ? 'Lưu thay đổi trước khi thực hiện hành động này' : `Chuyển sang: ${a.next_state}`}
          onClick={() => void run(a.action)}
        >
          {a.action}
        </Button>
      ))}
    </div>
  );
}
