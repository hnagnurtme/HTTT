import { zodResolver } from '@hookform/resolvers/zod';
import { isAxiosError } from 'axios';
import { ArrowRight, ArrowUpRight, Locked, Menu, Moon, Screen, Sun, User, View, ViewOff } from '@carbon/icons-react';
import { useState } from 'react';
import { useForm, useFormState } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { APP_NAME } from '@/components/nav-items';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useAuth } from '@/hooks/useAuth';
import { LANGUAGES, setLanguage, type Language } from '@/i18n';
import { FRAPPE_DESK_URL } from '@/lib/public-docs';
import { useThemeMode, type ThemeMode } from '@/lib/theme';
import { Alert, BrandLogo, Button, Field, IconButton, Input } from '@/shared/ui';

const schema = z.object({
  username: z.string().trim().min(1, 'Nhập tên đăng nhập hoặc email'),
  password: z.string().min(1, 'Nhập mật khẩu'),
});
type Values = z.infer<typeof schema>;

/**
 * Sign-in: ported 1:1 from device-service LoginPage layout (warm waves left, city dusk right,
 * glass settings menu, brand gradient submit), wired to Frappe session auth (/api/method/login).
 */
export default function LoginPage() {
  const { t } = useTranslation('auth');
  const { user, isCheckingSession, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { username: '', password: '' } });
  const { isSubmitting, errors } = useFormState({ control: form.control });

  const from = (location.state as { from?: string } | null)?.from ?? '/home';
  if (!isCheckingSession && user) return <Navigate to={from} replace />;

  const submit = form.handleSubmit(async ({ username, password }) => {
    setError(null);
    try {
      await login(username, password);
      navigate(from, { replace: true });
    } catch (err) {
      const status = isAxiosError(err) ? err.response?.status : undefined;
      setError(status === 401 || status === 403 ? 'Tên đăng nhập hoặc mật khẩu không đúng.' : 'Không thể đăng nhập. Thử lại sau.');
    }
  });

  return (
    <div className="relative grid min-h-dvh grid-cols-1 bg-card md:grid-cols-2">
      <SettingsMenu />
      <main className="relative flex items-center justify-center bg-login-waves px-8 py-24">
        <div className="absolute top-8 left-8 md:left-10">
          <BrandLogo hasTagline className="h-10" />
          <span className="sr-only">{t(APP_NAME)}</span>
        </div>
        <form onSubmit={(e) => void submit(e)} className="flex w-full max-w-login flex-col gap-4.5" noValidate>
          <div>
            <h1 className="m-0 text-display">{t('Đăng nhập')}</h1>
            <p className="mt-1.5 mb-2 text-foreground-secondary">{t('Chào mừng trở lại! Vui lòng đăng nhập để tiếp tục.')}</p>
          </div>
          {error && <Alert tone="danger" title={t(error)} />}
          <Field label={t('Tên đăng nhập hoặc Email')} error={errors.username?.message && t(errors.username.message)}>
            <Input {...form.register('username')} type="text" autoComplete="username" icon={<User aria-hidden />} autoFocus />
          </Field>
          <Field label={t('Mật khẩu')} error={errors.password?.message && t(errors.password.message)}>
            <Input
              {...form.register('password')}
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              icon={<Locked aria-hidden />}
              trailing={
                <IconButton
                  size="sm"
                  className="-mr-2"
                  label={showPassword ? t('Ẩn mật khẩu') : t('Hiện mật khẩu')}
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((v) => !v)}
                >
                  {showPassword ? <ViewOff /> : <View />}
                </IconButton>
              }
            />
          </Field>
          <Button type="submit" variant="brand" size="lg" className="mt-1 w-full" isLoading={isSubmitting}>
            {t('Đăng nhập')} {!isSubmitting && <ArrowRight aria-hidden />}
          </Button>
        </form>
      </main>
      <BrandPanel />
    </div>
  );
}

const BRAND_FACTS = [
  ['16', 'nghiệp vụ chuẩn 2026'],
  ['5', 'module chức năng'],
  ['3', 'mốc rà soát tự động'],
] as const;

function BrandPanel() {
  const { t } = useTranslation('auth');
  return (
    <aside className="relative hidden flex-col justify-center overflow-hidden bg-login-city p-10 text-white md:flex lg:p-16">
      <div className="max-w-lg">
        <p className="text-overline tracking-wide text-white/70 uppercase">{t('Hệ thống quản trị công')}</p>
        <h2 className="mt-4 text-hero text-balance">{t('Quản lý Quỹ đất công ích & Tài sản công')}</h2>
        <p className="mt-5 max-w-md text-subheading font-normal text-pretty text-white/80">
          {t(
            'Số hóa hồ sơ quỹ đất 5%, hạ tầng công cộng và thiết bị cấp Xã/Phường, kết hợp AI Agent rà soát hạn hợp đồng, lịch bảo trì và kiểm kê định kỳ.',
          )}
        </p>
        <Button asChild variant="ghost" className="mt-6 self-start border border-white/40 text-white hover:bg-white/10 hover:text-white">
          <a href={FRAPPE_DESK_URL} target="_blank" rel="noopener noreferrer">
            {t('Mở Frappe Desk (/app)')} <ArrowUpRight aria-hidden />
          </a>
        </Button>
        <dl className="mt-10 flex gap-10 border-t border-white/20 pt-6">
          {BRAND_FACTS.map(([value, label]) => (
            <div key={label} className="flex flex-col-reverse">
              <dt className="mt-1 text-label text-white/70">{t(label)}</dt>
              <dd className="text-metric tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
      </div>
    </aside>
  );
}

const GLASS_MENU = 'w-52 md:border-white/20 md:bg-black/25 md:text-white md:shadow-none md:backdrop-blur-md';
const GLASS_LABEL = 'text-caption text-muted-foreground md:text-white/65';
const GLASS_ITEM = 'md:focus:bg-white/12 md:focus:text-white';

function SettingsMenu() {
  const { t, i18n } = useTranslation('auth');
  const { mode, setMode } = useThemeMode();
  return (
    <div className="absolute top-6 right-6 z-10">
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <IconButton label={t('Cài đặt hiển thị')} className="md:text-white md:hover:bg-white/10 md:hover:text-white">
            <Menu />
          </IconButton>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className={GLASS_MENU}>
          <DropdownMenuLabel className={GLASS_LABEL}>{t('Giao diện')}</DropdownMenuLabel>
          <DropdownMenuRadioGroup value={mode} onValueChange={(v) => setMode(v as ThemeMode)}>
            <DropdownMenuRadioItem value="light" className={GLASS_ITEM}>
              <Sun /> {t('Sáng')}
            </DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="dark" className={GLASS_ITEM}>
              <Moon /> {t('Tối')}
            </DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="system" className={GLASS_ITEM}>
              <Screen /> {t('Theo hệ thống')}
            </DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
          <DropdownMenuSeparator className="md:bg-white/15" />
          <DropdownMenuLabel className={GLASS_LABEL}>{t('Ngôn ngữ')}</DropdownMenuLabel>
          <DropdownMenuRadioGroup value={i18n.language} onValueChange={(v) => setLanguage(v as Language)}>
            {LANGUAGES.map((l) => (
              <DropdownMenuRadioItem key={l.code} value={l.code} lang={l.code} className={GLASS_ITEM}>
                {l.label}
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuRadioGroup>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
