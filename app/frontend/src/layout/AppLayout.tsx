import { Suspense, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Outlet, useLocation } from 'react-router-dom';
import { Menu } from '@carbon/icons-react';
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from '@/components/ui/sheet';
import { APP_NAME, NAV_GROUPS, navEntryOf } from '@/components/nav-items';
import { FloatingChatDrawer } from '@/features/ai/components/FloatingChatDrawer';
import { useAuth } from '@/hooks/useAuth';
import { cn } from '@/lib/utils';
import { useMinWidth } from '@/lib/use-media-query';
import { IconButton, PageSkeleton, skeletonKindOf } from '@/shared/ui';
import { PageCrumbContext, type PageCrumb } from './page-crumb';
import { readSidebarCollapsed, writeSidebarCollapsed } from './sidebar-state';
import { Sidebar } from './sidebar';
import { Topbar } from './topbar';

export function AppLayout() {
  const { t, i18n } = useTranslation('layout');
  const { pathname } = useLocation();
  const { user, hasAnyRole } = useAuth();
  const isWide = useMinWidth('lg');
  const [pageCrumb, setCrumb] = useState<PageCrumb | null>(null);
  const [isMenuOpen, setMenuOpen] = useState(false);
  const [isCollapsed, setCollapsed] = useState(() => readSidebarCollapsed(user?.id));

  if (isWide && isMenuOpen) setMenuOpen(false);
  const entry = navEntryOf(pathname);
  const crumb = pageCrumb?.path === pathname ? pageCrumb.label : null;

  const groups = NAV_GROUPS.filter((g) => hasAnyRole(g.allowedRoles))
    .map((g) => ({ ...g, items: g.items.filter((i) => hasAnyRole(i.allowedRoles)) }))
    .filter((g) => g.items.length > 0);

  useEffect(() => {
    document.title = [crumb, entry && t(entry.label), t(APP_NAME)].filter(Boolean).join(' - ');
  }, [crumb, entry, t, i18n.language]);

  useEffect(() => {
    document.getElementById('main')?.scrollTo({ top: 0 });
  }, [pathname]);

  const toggleCollapsed = () => {
    writeSidebarCollapsed(user?.id, !isCollapsed);
    setCollapsed(!isCollapsed);
  };

  const menuButton = isWide ? null : (
    <SheetTrigger asChild>
      <IconButton label={t('Mở menu')} tooltip={false}>
        <Menu />
      </IconButton>
    </SheetTrigger>
  );

  return (
    <>
    <Sheet open={isMenuOpen} onOpenChange={setMenuOpen}>
      <div className="flex h-dvh overflow-hidden bg-background">
        {isWide && (
          <aside className={cn('shrink-0 border-r transition-[width] duration-200', isCollapsed ? 'w-rail' : 'w-sidebar')}>
            <Sidebar groups={groups} isCollapsed={isCollapsed} onToggleCollapsed={toggleCollapsed} />
          </aside>
        )}
        {!isWide && (
          <SheetContent side="left" className="w-sidebar gap-0 p-0">
            <SheetTitle className="sr-only">{t(APP_NAME)}</SheetTitle>
            <SheetDescription className="sr-only">{t('Điều hướng')}</SheetDescription>
            <Sidebar groups={groups} onNavigate={() => setMenuOpen(false)} />
          </SheetContent>
        )}
        <div className="flex min-w-0 flex-1 flex-col">
          <Topbar menuButton={menuButton} section={t(entry?.label ?? APP_NAME)} sectionTo={entry?.key} item={crumb} />
          <main id="main" className="relative min-h-0 flex-1 overflow-y-auto px-4 pt-5 pb-12 md:px-8 md:pt-7">
            <div className="mx-auto w-full max-w-content">
              <PageCrumbContext.Provider value={setCrumb}>
                <Suspense fallback={<PageSkeleton kind={skeletonKindOf(pathname)} />}>
                  <Outlet />
                </Suspense>
              </PageCrumbContext.Provider>
            </div>
          </main>
        </div>
      </div>
    </Sheet>
    <FloatingChatDrawer />
    </>
  );
}
