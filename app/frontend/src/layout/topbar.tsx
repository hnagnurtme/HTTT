import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { ArrowLeft, Help, Launch } from '@carbon/icons-react';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { FRAPPE_DESK_URL } from '@/lib/public-docs';
import { Button } from '@/shared/ui';
import { AccountMenu } from './account-menu';

export function Topbar({
  menuButton,
  section,
  sectionTo,
  item,
}: {
  menuButton?: ReactNode;
  section?: string;
  sectionTo?: string;
  item?: string | null;
}) {
  const { t } = useTranslation('layout');
  return (
    <header className="flex h-appbar shrink-0 items-center gap-3.5 border-b bg-card pr-3 pl-3 md:pr-5 md:pl-4">
      {menuButton}
      <nav aria-label={t('Vị trí trang')} className="flex min-w-0 flex-1 items-center gap-2">
        {item && sectionTo ? (
          <>
            <Link
              to={sectionTo}
              aria-label={t('Quay lại {{section}}', { section: section ?? '' })}
              className="grid size-8 shrink-0 place-items-center rounded-control text-foreground-secondary outline-none hover:bg-sunken focus-visible:ring-3 focus-visible:ring-ring"
            >
              <ArrowLeft className="size-4" aria-hidden />
            </Link>
            <Link to={sectionTo} className="hidden shrink-0 text-heading font-medium text-muted-foreground hover:text-foreground sm:block">
              {section}
            </Link>
            <span className="hidden text-heading text-border-strong sm:block" aria-hidden>
              /
            </span>
            <h1 className="m-0 min-w-0 truncate text-heading">{item}</h1>
          </>
        ) : (
          <h1 className="m-0 min-w-0 truncate text-heading">{section}</h1>
        )}
      </nav>
      <SupportMenu />
      <AccountMenu />
    </header>
  );
}

function SupportMenu() {
  const { t } = useTranslation('layout');
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" aria-label={t('Hỗ trợ')} className="max-md:w-control max-md:px-0">
          <Help aria-hidden /> <span className="hidden md:inline">{t('Hỗ trợ')}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64">
        <DropdownMenuLabel className="text-caption text-muted-foreground">{t('Tài liệu hệ thống')}</DropdownMenuLabel>
        <DropdownMenuItem asChild>
          <a href={FRAPPE_DESK_URL} target="_blank" rel="noreferrer">
            <span className="flex-1">{t('Mở Frappe Desk (/app)')}</span>
            <Launch aria-hidden className="text-muted-foreground" />
          </a>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
