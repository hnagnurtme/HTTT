# Frontend UI Conventions

React 19 SPA on Tailwind v4, with Radix (shadcn) underneath for behaviour. The look follows the
VEEP Platform mockup (plans/261126-1420-ui-mockup-wave); the system rules are ported from RTS
(plans/261126-1357-ui-system-refactor). A decision lives in one place: a value in a token in
`src/index.css`, a shape in a primitive in `src/shared/ui/`. Feature code only chooses.

## Tokens and theme

`src/index.css` has two layers. Layer 1 is raw scales (warm `--sand-*`/`--ink-*` and `--umber-*`
for dark, `--copper-*`, `--sun-*`, plus `--slate-*`, `--night-*`, `--blue-*`, `--green-*`,
`--amber-*`, `--red-*`, `--violet-*`), read only by layer 2. The values are the mockup's VEEP theme
(`#veep-theme` in the mockup file): warm neutrals, a copper accent, info and charts kept blue. Layer 2 is
the semantic tokens components use; `.dark` overrides layer 2 only. The default Tailwind palette does
not compile (`--color-*: initial`).

| Meaning | Tokens |
|---|---|
| Surfaces | `background`/`canvas` (mockup `--bg`), `card` (surface), `muted` (surface-2: table header, row hover), `sunken` (surface-3: hover, skeleton, segmented track), `popover`, `overlay` |
| Text | `foreground`, `foreground-secondary` (text-2), `muted-foreground` (text-3) |
| Lines | `border`, `border-strong`, `input` |
| Accent copper (VEEP theme): primary action, selection, focus, links | `primary`, `primary-hover`, `primary-foreground`, `primary-ink`, `primary-light` (accent-bg), `primary-border` (accent-bd), `ring`; primary buttons are flat (`primary` fill); `primary-light` is for row selection and the focus halo only |
| Brand: the VEEP logo's orange and sun gradient (avatar, login) | `brand`, `brand-deep`, `brand-foreground`, `brand-yellow`, `brand-orange`, `--brand-gradient` (`bg-brand-gradient`, the login button) |
| Status families | `success` (ok), `warning` (warn), `danger` (crit), `neutral` (off), `info`, `maint`; each with ink, `-light`, `-border`, `-solid`, `-foreground` |
| Toast (dark in both themes) | `toast`, `toast-foreground`, `toast-success`, `toast-danger` |

Old names (`lime*`, `ok`, `warn*`, `destructive-ink/-soft`, `faint`, `brand-ink`, `brand-light`)
remain as aliases until phase 8. `src/test/theme-contrast.test.ts` fails any text pair under 4.5:1
in either theme; where a mockup ink falls short on its own tint it is one step darker (light) or
lighter (dark), noted in `index.css`.

**Type.** Inter (variable, `@fontsource-variable/inter`, same face as the API docs) and JetBrains Mono, self-hosted with `@fontsource` (Vietnamese
subsets, no CDN). Roles: `text-display` 30/700 (login), `text-metric` 28/700 (KPI value),
`text-title` 22/600 (detail title), `text-heading` 18/600 (topbar, modal), `text-subheading` 16/600,
`text-body` 14, `text-label` 13, `text-caption` 12, `text-overline` 11/600 (table header and the
workspace subtitle only; the mockup wins over the 12 px floor there). Digits are tabular everywhere.

**Shape.** Radius roles: `rounded-inner` 6 (small buttons), `rounded-control` 8 (buttons, fields),
`rounded-well` 10, `rounded-surface` 12 (cards), `rounded-overlay` 14 (modal), `rounded-pill`.
Elevation: `shadow-floating` (mockup `--shadow`), `shadow-overlay` (`--shadow-lg`); cards have a
border and no shadow. Heights: `h-control-sm` 30, `h-control` 36, `h-field` 40, `h-control-lg` 44,
`h-appbar` 56.

**Guardrails.** `pnpm lint` runs `pnpm lint:ui` (`scripts/check-ui-conventions.mjs`): hex colours,
the default palette, arbitrary lengths, radius/type/shadow outside the roles, `h-N w-N` pairs, emoji,
text on a pale tint (F1), gradients outside the login (F2), and importing the shadcn
`@/components/ui/button` outside `components/ui` (F3: use `Button` / `IconButton` from `@/shared/ui`).
It runs against a baseline that may only shrink (`pnpm lint:ui --write-baseline` after fixing).
ESLint flags raw `<button>`/`<input>` outside `src/shared/ui`, `src/components` and `src/layout`.

## Primitives (`@/shared/ui`)

Import from `@/shared/ui` only. Each wraps Radix where behaviour is needed.

| Primitive | Mockup | Notes |
|---|---|---|
| `Button` | `.btn` | `variant`: `primary` (solid orange, one per view), `default`/`secondary` (surface + strong border), `danger` (red outline), `danger-fill`, `ghost` (toolbar, grey hover), `link`, `brand` (login only); `size` `sm` 30, `md` 36, `lg` 44; `isLoading`; `type="button"` by default; `asChild` for links. No gradients except `brand` |
| `IconButton` | `.ibtn` | 34 px (`sm` 30); `label` required (aria-label + tooltip); `isBordered`; `tone="danger"` |
| `Badge` | | Never pale text on a pale tint. `variant` `status` (dot + word, default for a status tone), `solid` (status fill, for a level that needs action), `label` (outlined grey pill, default for `neutral`); a string child is translated |
| `Delta` | | change against a previous period: arrow + coloured text, no background |
| `Card`, `CardHeader`, `CardBody` | `.card`, `.card-h` | 12 px, border, header with icon, title, actions |
| `Field`, `Input`, `Textarea`, `Select` | `.field`, `.inp` | 40 px; accent border + 3 px ring on focus; `Field` links label, hint and error (`aria-describedby`, `aria-invalid`); `Input` takes `icon` and `trailing` |
| `Chip`, `ChipGroup` | `.chip` | 32 px pill filter, solid foreground fill when on (`aria-pressed`) |
| `Segmented` | `.seg` | single choice on a sunken track (radio group) |
| `Tabs` | `.tab` | underline tabs (foreground bar on the open tab) with optional outlined `count`; panes mount on first visit and stay |
| `EmptyState` | `.empty` | 56 px icon tile, title, one line, one action; `isCompact` inside cards and tables. A chart's empty state is the outlined pill instead (Charts, States) |
| `Alert` | | inline message on the surface: hairline, 3 px rule and icon in the tone, foreground text; `danger` is `role=alert` |
| `Modal` | `.modal` | Radix Dialog; `size` `sm` 440, `md` 560, `wide` 760, `xl` 1060; header, scrolling body, footer |
| `Toaster` | `.toast` | ported from RTS: card with a tone icon and a close button, top right corner, 5 s; raise toasts through `lib/notify.ts` |
| `PageHeader` | `.phead` | list page: description + actions (the topbar names the page); detail page: `title` + `meta` |
| `FactStrip` | `.kvi` | label-over-value facts under a detail title |
| `KpiCard`, `KpiGrid` | `.kpi`, `.kgrid` | analytics card: label, 28/700 figure, hint; bare muted icon; `isAlert` draws border and figure in danger; `to` makes it a link |
| `BrandLogo` | `.veep-logo` | the VEEP logo (`src/assets/brand`): colour artwork on light, reverse on dark (`tone` `auto`/`colour`/`reverse`) |
| `BrandMark` | `.ws-logo` | a glyph tile, for spots too small for the logo |
| `Skeleton`, `SkeletonLines`, `CardSkeleton`, `PageSkeleton` | | `PageSkeleton kind` `list|detail|dashboard`, picked by `skeletonKindOf(pathname)` |
| `ConfirmDialog` | | yes/no; `onConfirm` may return a promise |

Old components in `src/components` (`EmptyState`, `SegmentedTabs`, `PageHeader`, `skeletons`,
`IconAction`) now delegate to these; screens move to `@/shared/ui` as they are rebuilt. `Pill` and
`Callout` are gone (use `Badge` and `Alert`), and so is the shadcn `Button` in features.

Moving a legacy shadcn `Button`: no `variant` or `default` is the filled action, so it becomes
`variant="primary"` (keep one per view where the screen allows); `outline`/`secondary` is the
default bordered button; `ghost` stays; `destructive` is `danger-fill`; `sm`/`xs` drop to `md` (the
legacy button already drew 36 px); an `icon*` size is an `IconButton` with a `label`.

## Tables (`@/shared/ui` table kit, RTS D7/D8)

- `DataTable` on typed columns (`TableColumn`: `id`, `header`, `cell`, `kind`, `width`, `hideBelow`,
  `hideable`). `kind` sets alignment: numbers and actions end, booleans centre.
- Look: 11 px uppercase header on the card surface with a bottom border, 12/10 px cells with 16 px outer padding,
  row hover `muted`, highlighted row `selected` grey.
- **No row click.** The `IdentityCell` link is how a row navigates. Actions are the last column,
  "Thao tác", right-aligned `RowActions` (bordered IconButtons with tooltips; `tone="danger"` with a
  `confirm` goes through ConfirmDialog), sticky to the right from `md` with an opaque cell.
- **Six states** inside the card (`tableStateOf` from a query and the active filters): `loading`
  (skeleton rows), `reloading` (rows kept, thin bar), `ready`, `empty`, `no-results`, `error` with retry.
  A failed refetch keeps the previous result and shows a warning inside the card.
- **Toolbar** inside the card: `TableToolbar` (search, up to four filters, `ColumnVisibilityMenu`,
  reload, actions) and `FilterChips` for the active filters. Filters are select-shaped controls
  (`FilterChip`). Filters, page and sort live in the URL (`useSearchFilters`); hidden columns live
  in localStorage per table id (`useColumnVisibility`).
- **Footer:** `Pagination` (numbered pages with gaps, icon previous/next, rows per page) for offset
  lists; `Pager` (previous/next only) for keyset lists.
- **Phones:** `<table data-stacked>` turns each row into label/value pairs (`td[data-label]`, CSS in
  `index.css`); no sideways scroll.
- The older `src/components/data-table.tsx` API (expandable rows, sticky first column, `maxHeight`,
  `toolbar` slot) delegates to the shared table. New lists use the kit directly.

## Charts (`@/shared/ui` chart kit, `src/shared/ui/chart/`)

Charts follow the mockup's chart screens; the time-series drawing is ported from RTS
(`apps/web/src/shared/ui/chart`) and runs on ECharts.

- **Pieces.** `ChartCard` (card header with title, icon, description, `actions` such as a
  `Segmented` range, then `figures`, the plot and a `legend`), `ChartFigures` (label over value,
  "Hiện tại / Cao nhất"), `ChartLegend` (swatch + name + optional count), `LineChart`, `BarChart`,
  `DonutChart`.
- **LineChart.** `series` of `{ id, label, points: { t, v, min?, max?, note? }[], tone?, isCompare? }`.
  The main series is a 2 px line; with `bucket` `1h`/`1d` and min/max it draws the min-max band
  under the average (stacked with `stackStrategy: 'all'`, so negative bands hug their line), a
  missing bucket breaks the line. Two or more missing buckets are shaded, and isolated readings get markers.
  Daily buckets use the database calendar day in both the plot and its accessible summary. Raw readings get
  a 10% wash instead. The latest reading is marked; a compare series is dashed; `reference` lines
  are dashed with a label; `window` pins the axis to the range asked for; `isZoomable` adds the
  zoom strip (the Dữ liệu history). Use the strip to zoom. Scrolling over the plot scrolls the page.
- **BarChart.** Amounts from zero: `bars` (`key`, axis `label`, tooltip `title`, `values` per
  series), one series or several stacked bottom to top; `highlightIndex` draws the current period
  solid and the rest at 72%, with its label in strong ink. Bars are at most 24 px with a 4 px top.
- **DonutChart.** Plain SVG: segments by status tone, headline and caption in the ring, a legend
  with counts beside it.
- **States.** Every chart takes `isLoading`, `error` (pass it only when there is no data),
  `onRetry`, `emptyText`: a plot-shaped skeleton, an error with "Thử lại", or the empty line ("Chưa
  có dữ liệu trong khoảng này") as an outlined pill over a faint, static outline of the plot at the
  plot's height (`ChartEmpty`). A chart never shows a blank plot.
- **Accessibility.** The chart is `role="img"` named by a summary of its numbers (range, latest,
  total); legend text carries identity, never colour alone; the plot takes focus and the arrow keys
  (Home/End) walk readings and skip missing buckets with the tooltip. Nothing animates.
- **Colour.** Tokens only: the main series is `--chart-1` (blue, as the mockup keeps charts),
  statuses use their `-solid`, references their ink. The canvas cannot read `var()`, so
  `useChartPalette()` resolves the tokens from the document and again when `.dark` flips.
- **Loading.** The exported components import no ECharts; each loads its plot (`line-plot.tsx`,
  `bar-plot.tsx`, and through them `echarts-base.tsx`) on demand, so the library (~580 kB, 196 kB
  gzip) never enters the entry chunk. Nothing outside `shared/ui/chart` imports `echarts`.
- **Tests.** What a plot draws is tested on the pure option builders (`line-option.ts`,
  `bar-option.ts`); jsdom has no canvas, so component and page tests mock the plot module.

## Shell (`src/layout`)

- Sidebar 264 px (`w-sidebar`), folds to a 68 px rail (`w-rail`) per user (`sidebar-state.ts`).
  Top: the workspace block (mark, product, project; opens the project picker). Nav groups are
  parents with children under a left rule; pinned groups (Quản trị) sit at the bottom, and the fold
  toggle ("Thu gọn thanh bên") at the very foot (wide screens only). Active item: grey `sunken` fill
  + foreground semibold. Folded: icons with tooltips.
- Topbar 56 px: menu button for the sheet (phones only), breadcrumb `Section / item` with a back
  arrow to the list as it was left (`listUrl`), then text + icon actions on the right: "Tài liệu
  API" (from `md`), the "Hỗ trợ" menu (OpenAPI JSON and the Markdown docs for agents, from
  `lib/public-docs.ts`; icon only on phones), and the account menu (theme, language, sign out).
  Detail pages set the item with `usePageCrumb(name)`.
- Content padding 20/28/40 (16 on phones); `main` scrolls inside an `h-dvh` frame. Routes are lazy;
  the `Suspense` boundary is inside the shell with a page-shaped skeleton, so the frame stays.
- Heavy dependencies load on demand: Scalar on the API docs route, ECharts in the chart plots.
- Every control send goes through a `ConfirmDialog` naming the point, the device and the value.

## Polling queries

Keep the last data through a failed refetch: `isError && !data` is the error state; otherwise show a
warning, not an error.

## Login

`src/features/auth/pages/LoginPage.tsx`: two columns from `md` (logo and form on warm waves; the VEEP city panel
with the reverse logo, the tagline and the theme switch; the submit button in the `brand` gradient), one column on phones. react-hook-form + zod through `Field` and
`Input` (`form.register`); `useFormState` for submitting state and errors (the `formState` proxy
breaks the React Compiler); `Alert tone="danger"` for 401 and other failures. Redirects to
`state.from` or `/home`. Test: `LoginPage.test.tsx`.

## Form Conventions

**react-hook-form + zod:** All forms use Vietnamese-localized messages. `FormField` spreads `control` props (`id`, `aria-describedby`, `aria-invalid`, `aria-required`) onto the input control.

**Dialog forms:** Use `Dialog` with `form id={useId()}`. Submit button lives **outside** the form via the `form` attribute.

**Numeric inputs:** Use `type="text" inputMode="numeric"` text inputs; strip non-digits in `onChange` and store `null` (optional) or `NaN` (required, so zod's message shows). Zod schemas use `z.number()`, not `z.coerce`. Decimal fields keep the draft string while the user types and parse it at validation, accepting commas and dots.

**useWatch vs form.watch:** Use `useWatch({control, name})`, never `form.watch()` (React Compiler bails on the whole component).

**Preselect defaults:** Only preselect defaults while the field is empty; a background refetch must never override the user's selection.

**Write-only secrets:** Broker password, NS client secret, etc. are sent only when explicitly typed (not on unchanged reopens).

**Field names:** Never embed user data in react-hook-form field names (point names may contain `.`). Use arrays with index: `points[0].value`, not `point.MyPoint.value`.

**Render callbacks:** A child must never call a parent's `setState` during render. Report TanStack Query errors from `useEffect`, not during render.

**Device control override:** Per-point `control` override (`pointOverrides[point].control`): `false` blocks sending; `true` means nothing (defaults to Amigo's model). Only document `false` in UI.

**SegmentedTabs:** Mounts a pane on first visit and keeps it (hidden) so edits survive tab switches.

**Save-replace forms:** Use `blockEnterSubmit` from `src/lib/forms.ts` on the `<form>` to prevent Enter key submission.

**Field arrays (twin points):** Render `Controller`s inside a `DataTable` keyed by index via `useFieldArray`.

**Free-text-with-suggestions:** Plain `Input` + `<datalist>` for browser-native autocomplete.

**DataTable client paging:** Size select offers 25/50/100 rows per page.

**Submitting state:** Read RHF submitting state through `useFormState({control})`, never `form.formState.x` inline in JSX. React Compiler cannot memoize through object property access.

**Dialog payloads:** Dialogs keep the last open payload in state so titles don't blank during the close animation.

## Migration Complete

Phase 9 removed all antd code (2026-10-18). Deleted: `theme/app-theme.ts`, `ConfigProvider`/`AntApp` from `main.tsx`, and the `@layer antd` cascade rule. `src/index.css` now reads `@layer theme, base, components, utilities` only. All routes use shadcn/ui + Tailwind.

**Test polyfills:** `vitest.setup.ts` keeps ResizeObserver, scrollIntoView, and pointer capture (needed for Radix components and sonner's `useMediaQuery`).

## Query Error Pattern

Every TanStack Query on a page shows `<Alert tone="danger">` with a retry button on `isError`. Never render an empty state for errors — always alert the user.

## Test Helpers

`src/test/render.tsx` exports:

```ts
renderWithProviders(component, options?)
  // Wraps with React Query, auth, router, dark mode
  // Usage: render(<MyComponent />, { route: '/devices' })

mockViewport(width, height)
  // Mocks window.matchMedia for useMediaQuery
  // Usage: mockViewport(390, 800) for phone breakpoint
```

Example test:

```tsx
import { render, screen } from 'vitest';
import { renderWithProviders, mockViewport } from '@/test/render';

test('DataTable paginates on desktop', () => {
  renderWithProviders(<MyTable />, { route: '/devices' });
  expect(screen.getByText('Page 1 of 5')).toBeInTheDocument();
});

test('DateTimeRangePicker shows single pickers on phone', () => {
  mockViewport(390, 800);
  renderWithProviders(<DateTimeRangePicker />);
  expect(screen.getAllByRole('textbox')).toHaveLength(2); // two date inputs
});
```

**Polyfills in `vitest.setup.ts`:** ResizeObserver, scrollIntoView, pointer capture (needed for Radix components in jsdom).

## pnpm/Docker Lockfile Gotcha

**Local dev:** pnpm 12 with `minimumReleaseAge` (rejects packages < 24h old by default).

**Docker:** pnpm 9, uses frozen `pnpm-lock.yaml` (no age check).

**Symptom:** you install a new package locally, tests pass, Docker build fails with "version not found".

**Fix:**
1. Check if the package is too new (< 24h old).
2. Use `pnpm install --allow-newer` to override locally, test thoroughly.
3. After validation, regenerate the lock: `pnpm clean --lockfile` (removes `pnpm-workspace.yaml` if present; it breaks Docker build under pnpm 9).
4. Commit updated `pnpm-lock.yaml`.

No `pnpm.overrides` — pnpm 9 on Docker does not respect it.

## React Compiler

Enabled in `eslint.config.js`. Write plain code; no manual `useMemo`/`useCallback` needed. Libraries that return mutable objects (TanStack Table) get `'use no memo'` at the top of the file.

## Refs & Links

- Plan: [plans/261018-0101-shadcn-rewrite/plan.md](../plans/261018-0101-shadcn-rewrite/plan.md) (phases, deep links, risks)
- Stack: Tailwind 4.3.3, shadcn CLI 4.22, @carbon/icons-react (IBM Carbon; `Spinner` for busy states, `IconType` for icon props), react-hook-form + zod, react-day-picker, ECharts (chart kit)
- Layout: [src/components/app-shell.tsx](../app/src/components/app-shell.tsx) (icon rail, Sheet nav, account menu)
- Tokens: [src/index.css](../app/src/index.css) (color, spacing, font hierarchy)

## Languages

Vietnamese and English, picked in the account menu and in the sign-in page's corner menu, and kept in
`localStorage` (`app.lang`). `app/src/i18n` sets up react-i18next with the Vietnamese string as the
key: Vietnamese needs no catalogue, and a string missing from the English catalogue shows in Vietnamese, so a
screen can move over gradually.

- English lives in `app/src/i18n/locales/en/<namespace>.json`, one file per area: `common`
  (shared primitives, components and strings used by several areas), `layout`, `auth`,
  `connectivity`, `devices`, `telemetry`, `control`. A key sits in one file only (the i18n test
  checks it); every namespace falls back to the others, so a primitive finds its caller's string.
- In components, `const { t } = useTranslation('control')` (the area's namespace; shared code uses
  `useTranslation()`, which is `common`) and `t('Chuỗi tiếng Việt')`; placeholders as
  `t('Trang {{page}}', { page })`, with the same placeholders in the JSON file.
- Shared primitives (`EmptyState`, `Field`, `Select`, `PageHeader`, `KpiCard`, `Badge`,
  `StatusLabel`, `Alert`, `IconButton`, `Segmented`, `ConfirmDialog`, table headers) translate string
  props themselves (`useTr`). Pass user-defined names and identifiers in a React element or fragment to preserve literal text.
- zod messages stay Vietnamese keys and are translated where shown (`t(errors.x.message)`).
- One Vietnamese word with two meanings takes a context: `t('Quản trị', { context: 'role' })` reads
  `'Quản trị_role'` in the JSON file.
