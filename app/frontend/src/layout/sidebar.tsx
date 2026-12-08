import { useId, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronDown, ChevronSort, SidePanelClose, SidePanelOpen } from '@carbon/icons-react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { ALL_LOCATIONS } from '@/api/frappe-client';
import { APP_NAME, HOME_ITEM, navKeyOf, type NavGroup, type NavItem } from '@/components/nav-items';
import { useAuth } from '@/hooks/useAuth';
import { cn } from '@/lib/utils';
import { BrandLogo } from '@/shared/ui';

const ITEM =
  'relative flex w-full items-center gap-2.5 rounded-control px-2.5 text-foreground outline-none transition-colors hover:bg-sunken focus-visible:ring-3 focus-visible:ring-ring [&_svg]:size-4.5 [&_svg]:shrink-0';
const ACTIVE = 'bg-sunken font-semibold text-foreground hover:bg-sunken [&_svg]:text-foreground';

export function Sidebar({
  groups,
  isCollapsed = false,
  onToggleCollapsed,
  onNavigate,
}: {
  groups: NavGroup[];
  isCollapsed?: boolean;
  onToggleCollapsed?: () => void;
  onNavigate?: () => void;
}) {
  const { t } = useTranslation('layout');
  const { pathname } = useLocation();
  const active = navKeyOf(pathname);
  const main = groups.filter((g) => !g.isPinned);
  const pinned = groups.filter((g) => g.isPinned);
  const body = (list: NavGroup[]) =>
    isCollapsed
      ? list.map((g) => <RailGroup key={g.label} group={g} active={active} />)
      : list.map((g) => <Group key={g.label} group={g} active={active} onNavigate={onNavigate} />);

  return (
    <div className="flex h-full flex-col bg-card">
      <WorkspaceBlock isCollapsed={isCollapsed} isInSheet={Boolean(onNavigate)} />
      <nav aria-label={t('Điều hướng')} className={cn('flex flex-1 flex-col gap-0.5 overflow-y-auto px-3 py-2.5', isCollapsed && 'items-center')}>
        <Item item={HOME_ITEM} isActive={active === HOME_ITEM.key} isCollapsed={isCollapsed} onNavigate={onNavigate} />
        {body(main)}
      </nav>
      {pinned.length > 0 && (
        <div className={cn('flex flex-col gap-0.5 border-t px-3 pt-2 pb-3', isCollapsed && 'items-center')}>{body(pinned)}</div>
      )}
      {onToggleCollapsed && <FoldToggle isCollapsed={isCollapsed} onToggle={onToggleCollapsed} />}
    </div>
  );
}

function FoldToggle({ isCollapsed, onToggle }: { isCollapsed: boolean; onToggle: () => void }) {
  const { t } = useTranslation('layout');
  const label = isCollapsed ? t('Mở rộng thanh bên') : t('Thu gọn thanh bên');
  const button = (
    <button
      type="button"
      aria-label={isCollapsed ? label : undefined}
      aria-expanded={!isCollapsed}
      onClick={onToggle}
      className={cn(ITEM, 'text-label text-foreground-secondary [&_svg]:text-foreground-secondary', isCollapsed ? 'h-10 w-11 justify-center px-0' : 'h-9')}
    >
      {isCollapsed ? <SidePanelOpen aria-hidden /> : <SidePanelClose aria-hidden />}
      {!isCollapsed && <span className="min-w-0 flex-1 truncate text-left">{label}</span>}
    </button>
  );
  return (
    <div className={cn('flex shrink-0 border-t px-3 py-2', isCollapsed && 'justify-center')}>
      <Tooltip>
        <TooltipTrigger asChild>{button}</TooltipTrigger>
        {isCollapsed && <TooltipContent side="right">{label}</TooltipContent>}
      </Tooltip>
    </div>
  );
}

function Item({
  item,
  isActive,
  isCollapsed,
  isChild = false,
  onNavigate,
}: {
  item: NavItem;
  isActive: boolean;
  isCollapsed: boolean;
  isChild?: boolean;
  onNavigate?: () => void;
}) {
  const { t } = useTranslation('layout');
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const link = (
    <Link
      to={item.key}
      aria-label={isCollapsed ? t(item.label) : undefined}
      aria-current={isActive ? 'page' : undefined}
      onClick={(e) => {
        if (item.key === pathname) {
          e.preventDefault();
          navigate(item.key, { replace: true });
        }
        onNavigate?.();
      }}
      className={cn(
        ITEM,
        isCollapsed ? 'h-10 w-11 justify-center px-0' : isChild ? 'h-8.5 text-label' : 'h-9.5 font-medium',
        !isActive && '[&_svg]:text-foreground-secondary',
        isActive && ACTIVE,
      )}
    >
      <item.icon aria-hidden className={cn(isChild && 'size-4!')} />
      {!isCollapsed && <span className="min-w-0 flex-1 truncate">{t(item.label)}</span>}
    </Link>
  );
  if (!isCollapsed) return link;
  return (
    <Tooltip>
      <TooltipTrigger asChild>{link}</TooltipTrigger>
      <TooltipContent side="right">{t(item.label)}</TooltipContent>
    </Tooltip>
  );
}

function Group({ group, active, onNavigate }: { group: NavGroup; active: string | undefined; onNavigate?: () => void }) {
  const { t } = useTranslation('layout');
  const hasActive = group.items.some((i) => i.key === active);
  const [isOpen, setOpen] = useState(true);
  const listId = useId();
  return (
    <div className="flex flex-col">
      <button
        type="button"
        aria-expanded={isOpen}
        aria-controls={listId}
        onClick={() => setOpen((v) => !v)}
        className={cn(ITEM, 'h-9.5 font-medium [&_svg]:text-foreground-secondary', hasActive && !isOpen && ACTIVE)}
      >
        <group.icon aria-hidden />
        <span className="min-w-0 flex-1 truncate text-left">{t(group.label)}</span>
        <ChevronDown aria-hidden className={cn('size-4! text-muted-foreground transition-transform', !isOpen && '-rotate-90')} />
      </button>
      <div id={listId} hidden={!isOpen} className="mb-1 ml-4.75 flex flex-col gap-0.5 border-l pl-2">
        {group.items.map((item) => (
          <Item key={item.key} item={item} isActive={item.key === active} isCollapsed={false} isChild onNavigate={onNavigate} />
        ))}
      </div>
    </div>
  );
}

function RailGroup({ group, active }: { group: NavGroup; active: string | undefined }) {
  return (
    <div className="mt-1.5 flex flex-col items-center gap-0.5 border-t pt-1.5">
      {group.items.map((item) => (
        <Item key={item.key} item={item} isActive={item.key === active} isCollapsed />
      ))}
    </div>
  );
}

function WorkspaceBlock({ isCollapsed, isInSheet }: { isCollapsed: boolean; isInSheet: boolean }) {
  const { t } = useTranslation('layout');
  const { user, locationId, locationName, switchLocation } = useAuth();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const locations = user?.locations ?? [];
  const isAdmin = Boolean(user?.roles.includes('System Manager') || user?.roles.includes('PAAMS Admin') || user?.roles.includes('PAAMS Leader'));
  const canSwitch = locations.length > 1 || (isAdmin && locations.length > 0);
  const pick = (next: string) => {
    if (next === locationId) return;
    switchLocation(next);
    navigate(navKeyOf(pathname) ?? '/home', { replace: true });
  };
  const label = (
    <>
      <BrandLogo className={isCollapsed ? 'h-auto w-8' : 'h-6'} />
      {!isCollapsed && (
        <span className="min-w-0 flex-1 text-left leading-tight">
          <span className="block truncate text-body font-bold">{t(APP_NAME)}</span>
          <span className="block truncate text-overline font-normal tracking-normal text-muted-foreground">{locationName ?? t('Chưa chọn địa bàn')}</span>
        </span>
      )}
      {!isCollapsed && canSwitch && <ChevronSort aria-hidden className="size-4 shrink-0 text-muted-foreground" />}
    </>
  );
  const box = cn('flex h-appbar shrink-0 items-center gap-2.5 border-b', isCollapsed ? 'justify-center' : 'px-3.5', isInSheet && 'pr-12');
  if (!canSwitch) return <div className={box}>{label}</div>;
  return (
    <div className={box}>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button
            type="button"
            aria-label={t('Địa bàn: {{name}}. Đổi địa bàn', { name: locationName ?? '' })}
            className={cn(
              'flex min-w-0 items-center gap-2.5 rounded-control outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring',
              isCollapsed ? 'p-1' : '-mx-1.5 flex-1 p-1.5',
            )}
          >
            {label}
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="max-h-[60vh] w-64 overflow-y-auto">
          <DropdownMenuLabel className="text-caption text-muted-foreground">{t('Địa bàn')}</DropdownMenuLabel>
          <DropdownMenuRadioGroup value={locationId ?? ''} onValueChange={pick}>
            {isAdmin && (
              <>
                <DropdownMenuRadioItem value={ALL_LOCATIONS}>{t('Tất cả')}</DropdownMenuRadioItem>
                <DropdownMenuSeparator />
              </>
            )}
            {locations.map((loc) => (
              <DropdownMenuRadioItem key={loc.id} value={loc.id}>
                <span className="truncate">{loc.name}</span>
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuRadioGroup>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
