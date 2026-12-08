import { ChevronDown, Logout, Moon, Screen, Sun } from '@carbon/icons-react';
import { useTranslation } from 'react-i18next';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useAuth } from '@/hooks/useAuth';
import { LANGUAGES, setLanguage, type Language } from '@/i18n';
import { useThemeMode, type ThemeMode } from '@/lib/theme';

const THEME_LABELS: Record<ThemeMode, string> = { light: 'Sáng', dark: 'Tối', system: 'Theo hệ thống' };

export function AccountMenu() {
  const { t, i18n } = useTranslation('layout');
  const { user, locationName, logout } = useAuth();
  const { mode, setMode } = useThemeMode();
  const displayName = user?.fullName || user?.email || user?.id || '';
  const initial = displayName[0]?.toUpperCase() ?? '?';

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button
          type="button"
          aria-label={t('Tài khoản')}
          className="flex h-8.5 min-w-0 items-center gap-2 rounded-control px-1.5 text-label outline-none hover:bg-sunken focus-visible:ring-3 focus-visible:ring-ring"
        >
          <span className="grid size-7 shrink-0 place-items-center rounded-pill bg-brand text-caption font-semibold text-brand-foreground" aria-hidden>
            {initial}
          </span>
          <span className="hidden max-w-48 truncate md:block">{displayName}</span>
          <ChevronDown aria-hidden className="hidden size-4 text-muted-foreground md:block" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-60">
        <DropdownMenuLabel className="font-normal">
          <div className="truncate font-medium">{displayName}</div>
          <div className="truncate text-caption text-muted-foreground">
            {user?.primaryRole ? t(user.primaryRole, { context: 'role' }) : ''}
            {locationName ? ` - ${locationName}` : ''}
          </div>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuLabel className="text-caption text-muted-foreground">{t('Giao diện')}</DropdownMenuLabel>
        <DropdownMenuRadioGroup value={mode} onValueChange={(v) => setMode(v as ThemeMode)}>
          <DropdownMenuRadioItem value="light">
            <Sun /> {t(THEME_LABELS.light)}
          </DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="dark">
            <Moon /> {t(THEME_LABELS.dark)}
          </DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="system">
            <Screen /> {t(THEME_LABELS.system)}
          </DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuLabel className="text-caption text-muted-foreground">{t('Ngôn ngữ')}</DropdownMenuLabel>
        <DropdownMenuRadioGroup value={i18n.language} onValueChange={(v) => setLanguage(v as Language)}>
          {LANGUAGES.map((l) => (
            <DropdownMenuRadioItem key={l.code} value={l.code} lang={l.code}>
              {l.label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={() => void logout()}>
          <Logout /> {t('Đăng xuất')}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
