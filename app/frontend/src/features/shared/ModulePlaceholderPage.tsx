import { Task } from '@carbon/icons-react';
import { Badge, Card, CardBody, CardHeader, EmptyState, PageHeader } from '@/shared/ui';

export default function ModulePlaceholderPage({
  title,
  moduleCode,
  sprint,
  description,
}: {
  title: string;
  moduleCode: string;
  sprint: string;
  description: string;
}) {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        description={description}
        actions={
          <Badge variant="label" tone="info">
            {moduleCode} · {sprint}
          </Badge>
        }
      />
      <Card>
        <CardHeader icon={<Task />} title={title} />
        <CardBody>
          <EmptyState
            isCompact
            icon={Task}
            title={`Phân hệ ${title} đã sẵn sàng trên khung UI`}
            description={`Route và kiểm tra phân quyền đã kích hoạt. Nghiệp vụ & DocType của ${moduleCode} sẽ được nối ở ${sprint}.`}
          />
        </CardBody>
      </Card>
    </div>
  );
}
